package com.looperzone.split;

import android.app.Activity;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.ComponentName;
import android.content.Intent;
import android.content.pm.ApplicationInfo;
import android.graphics.Color;
import android.net.Uri;
import android.os.Bundle;
import android.util.Base64;
import android.view.View;
import android.webkit.*;
import android.widget.Toast;
import java.io.ByteArrayInputStream;
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;

public class MainActivity extends Activity {
  /** Reserved address for in-app pages; nothing is loaded from the internet. Do not change it: saved data belongs to this address. */
  private static final String HOME = "https://appassets.androidplatform.net/";
  private static final int SAVE = 1, OPEN = 2;
  private WebView web;
  private String pending;
  private ValueCallback<Uri[]> picker;
  private volatile String link = "";                        // a friend's link, kept until the page says it is done with it

  @Override protected void onCreate(Bundle b) {
    super.onCreate(b);
    if ((getApplicationInfo().flags & ApplicationInfo.FLAG_DEBUGGABLE) != 0) WebView.setWebContentsDebuggingEnabled(true);
    if (b == null) { take(getIntent()); new Thread(() -> Outbox.clean(getApplicationContext())).start(); }
    else link = b.getString("link", ""); // the phone may start this screen again at any time, for example when dark mode changes
    web = new WebView(this);
    web.setBackgroundColor(getColor(R.color.bg));
    web.getSettings().setJavaScriptEnabled(true);
    web.getSettings().setDomStorageEnabled(true);
    web.addJavascriptInterface(new Bridge(), "Android");
    web.setWebViewClient(new WebViewClient() {
      @Override public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
        Uri u = r.getUrl();
        if (r.hasGesture() && "https".equals(u.getScheme()) && !u.toString().startsWith(HOME)) {
          try { startActivity(new Intent(Intent.ACTION_VIEW, u)); } catch (Exception e) { say("No browser found"); }
        }
        return true;
      }
      @Override public WebResourceResponse shouldInterceptRequest(WebView v, WebResourceRequest r) {
        if (HOME.equals(r.getUrl().toString())) {
          try { return new WebResourceResponse("text/html", "utf-8", getAssets().open("index.html")); } catch (IOException ignored) { }
        }
        return new WebResourceResponse("text/plain", "utf-8", new ByteArrayInputStream(new byte[0]));
      }
    });
    web.setWebChromeClient(new WebChromeClient() {
      @Override public boolean onShowFileChooser(WebView v, ValueCallback<Uri[]> cb, FileChooserParams p) {
        if (picker != null) picker.onReceiveValue(null);
        picker = cb;
        try {
          startActivityForResult(new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("*/*"), OPEN);
        } catch (Exception e) { picker = null; return false; }
        return true;
      }
    });
    setContentView(web);
    web.loadUrl(HOME);
  }

  @Override protected void onNewIntent(Intent i) {
    super.onNewIntent(i);
    setIntent(i);
    take(i);
    if (!link.isEmpty()) web.evaluateJavascript("window.lzIncoming&&lzIncoming()", null);
  }

  @Override protected void onSaveInstanceState(Bundle b) { super.onSaveInstanceState(b); b.putString("link", link); }

  private void take(Intent i) {
    if (i != null && Intent.ACTION_VIEW.equals(i.getAction()) && i.getDataString() != null && (i.getFlags() & Intent.FLAG_ACTIVITY_LAUNCHED_FROM_HISTORY) == 0) link = i.getDataString();
  }

  /** Opens the list of apps to share with, without this app in it. */
  private void share(Intent i) {
    try { startActivity(Intent.createChooser(i, null).putExtra(Intent.EXTRA_EXCLUDE_COMPONENTS, new ComponentName[]{new ComponentName(this, MainActivity.class)})); } catch (Exception e) { say("Could not share"); }
  }

  private void say(String m) { Toast.makeText(this, m, Toast.LENGTH_LONG).show(); }

  @Override protected void onActivityResult(int req, int res, Intent data) {
    super.onActivityResult(req, res, data);
    Uri uri = res == RESULT_OK && data != null ? data.getData() : null;
    if (req == OPEN && picker != null) {
      picker.onReceiveValue(uri == null ? null : new Uri[]{uri});
      picker = null;
    } else if (req == SAVE && uri != null && pending != null) {
      try (OutputStream o = getContentResolver().openOutputStream(uri)) {
        o.write(pending.getBytes(StandardCharsets.UTF_8));
        Toast.makeText(this, "Saved", Toast.LENGTH_SHORT).show();
      } catch (Exception e) { Toast.makeText(this, "Could not save the file", Toast.LENGTH_LONG).show(); }
      pending = null;
    }
  }

  @Override public void onBackPressed() {
    web.evaluateJavascript("lzBack()", r -> { if (!"true".equals(r)) finish(); });
  }

  private class Bridge {
    @JavascriptInterface public String link() { return link; }
    @JavascriptInterface public void linkDone() { link = ""; }
    @JavascriptInterface public void shareText(String text) { runOnUiThread(() -> share(new Intent(Intent.ACTION_SEND).setType("text/plain").putExtra(Intent.EXTRA_TEXT, text))); }
    @JavascriptInterface public void sharePng(String name, String base64) {
      try {
        File f = Outbox.place(MainActivity.this, name);
        try (OutputStream o = new FileOutputStream(f)) { o.write(Base64.decode(base64, Base64.NO_WRAP)); }
        Uri u = Outbox.uri(f);
        Intent i = new Intent(Intent.ACTION_SEND).setType("image/png").putExtra(Intent.EXTRA_STREAM, u).addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
        i.setClipData(ClipData.newRawUri("Picture", u));
        runOnUiThread(() -> share(i));
      } catch (Exception e) { runOnUiThread(() -> say("Could not make the picture. Phone storage may be full.")); }
    }
    @JavascriptInterface public void copy(String text) { runOnUiThread(() -> getSystemService(ClipboardManager.class).setPrimaryClip(ClipData.newPlainText("Split", text))); }
    /** Hands a payment request to a payment app. This app never sees the payment. */
    @JavascriptInterface public boolean openUpi(String url) {
      if (!url.startsWith("upi://pay?")) return false;
      try { startActivity(Intent.createChooser(new Intent(Intent.ACTION_VIEW, Uri.parse(url)), null)); return true; } catch (Exception e) { return false; }
    }
    @JavascriptInterface public void setBars(String page, String bar, boolean light) {
      runOnUiThread(() -> {
        try {
          getWindow().setStatusBarColor(Color.parseColor(page));
          getWindow().setNavigationBarColor(Color.parseColor(bar));
          web.setBackgroundColor(Color.parseColor(page));
        } catch (IllegalArgumentException e) { return; }
        int flags = View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR | View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR;
        getWindow().getDecorView().setSystemUiVisibility(light ? flags : 0);
      });
    }
    @JavascriptInterface public void saveFile(String name, String text) {
      runOnUiThread(() -> {
        pending = text;
        try {
          startActivityForResult(new Intent(Intent.ACTION_CREATE_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType(name.endsWith(".csv") ? "text/csv" : name.endsWith(".pdf") ? "application/pdf" : "application/json").putExtra(Intent.EXTRA_TITLE, name), SAVE);
        } catch (Exception e) { Toast.makeText(MainActivity.this, "No file app found", Toast.LENGTH_LONG).show(); }
      });
    }
  }
}
