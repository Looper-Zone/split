"""Runs the real app on an emulator: opens a friend's link, shares text and a picture, copies, keeps data, goes back."""
import subprocess as sp, json, time, urllib.request, base64, io, re, sys
import websocket
from PIL import Image
P = 'com.looperzone.split'; bad = []
def adb(*a, raw=False):
    r = sp.run(['adb', *a], capture_output=True, timeout=120); return r.stdout if raw else (r.stdout + r.stderr).decode(errors='replace').strip()
sh = lambda c, **k: adb('shell', c, **k)
def ok(n, c, x=''):
    print(('ok   ' if c else 'FAIL ') + n, '' if c else x, flush=True)
    if not c: bad.append(n)
def shot(n):
    im = Image.open(io.BytesIO(adb('exec-out', 'screencap', '-p', raw=True))).convert('RGB'); im.thumbnail((300, 660)); b = io.BytesIO(); im.save(b, 'JPEG', quality=45); print(f'SHOT {n} ' + base64.b64encode(b.getvalue()).decode(), flush=True)
top = lambda: (re.findall(r'topResumedActivity=.*? (\S+/\S+)', sh('dumpsys activity activities')) or ['?'])[0]
def wait(f, t=20):
    e = time.time() + t
    while time.time() < e:
        try:
            v = f()
            if v: return v
        except Exception as x: v = x
        time.sleep(.5)
    return None
ws = None; N = 0
def crash(t, v, tb):
    import traceback; traceback.print_exception(t, v, tb)
    l = adb('logcat', '-d').splitlines(); k = [x for x in l if re.search(r'FATAL|AndroidRuntime: |chromium|cr_|F DEBUG|libc  |RenderProcess|has died|Killing|ActivityTaskManager: START|looperzone|lowmemorykiller', x) and not re.search('ziparchive|AppsFilter|ImeTracker|WindowManager', x)]
    print('top', top(), 'lines', len(l)); print('\n'.join(x[:260] for x in k[-90:]), flush=True); shot('crash')
sys.excepthook = crash
def attach():
    global ws
    pid = wait(lambda: sh(f'pidof {P}').strip()); adb('forward', 'tcp:9222', f'localabstract:webview_devtools_remote_{pid}')
    l = wait(lambda: [x for x in json.load(urllib.request.urlopen('http://127.0.0.1:9222/json')) if x['type'] == 'page'], 40)
    ws = websocket.create_connection(l[0]['webSocketDebuggerUrl'], suppress_origin=True, timeout=90)
def js(code):
    global N; N += 1
    ws.send(json.dumps({'id': N, 'method': 'Runtime.evaluate', 'params': {'expression': code, 'awaitPromise': True, 'returnByValue': True, 'userGesture': True}}))
    while True:
        m = json.loads(ws.recv())
        if m.get('id') == N:
            r = m['result']
            if 'exceptionDetails' in r: raise Exception(json.dumps(r['exceptionDetails'])[:400])
            return r['result'].get('value')
def has(sel): return wait(lambda: js(f'!!document.querySelector({json.dumps(sel)})'), 30)
click = lambda sel: js(f'document.querySelector({json.dumps(sel)}).click()')

APK = 'android/app/build/outputs/apk/debug/app-debug.apk'
LINK = 'https://looper-zone.github.io/split/app/#' + sp.run(['node', '-e', """
const S=require('./src/split.js');const g={id:'phone1',u:5,name:'Goa trip',icon:'beach',me:1,people:['Arun','Bala','Charan','Deepak'].map((n,i)=>({id:i+1,u:1,name:n,upi:i?'':'arun@okbank',out:0})),pays:[],reps:[],pool:null,
spends:[[400000,1,'Hotel','stay'],[200000,2,'Petrol','fuel'],[120000,3,'Beach dinner','food']].map(([amt,by,title,cat],i)=>({id:i+10,u:9,title,cat,amt,by,date:'2026-12-20',mode:'even',w:{1:1,2:1,3:1,4:1}}))};
process.stdout.write(S.pack(S.clean(g),[1]))"""], capture_output=True, text=True, check=True).stdout
# Google Play services updates itself on a fresh emulator and takes every open app down with it
sh('pm disable-user --user 0 com.google.android.gms; pm disable-user --user 0 com.android.vending'); time.sleep(5)
print(adb('install', '-r', '-g', APK)); adb('logcat', '-c')
perms = re.findall(r'android\.permission\.\S+', sh(f'dumpsys package {P}')); ok('no permissions asked', not perms, perms[:8])

sh(f'am start -W -a android.settings.APPLICATION_DETAILS_SETTINGS -d package:{P}'); time.sleep(3); shot('icon'); sh('input keyevent BACK'); time.sleep(2)
print(sh(f"am start -W -a android.intent.action.VIEW -d '{LINK}' {P}/.MainActivity")); attach(); print('WebView', js('navigator.userAgent'))
ok("a friend's link asks who I am", has('[data-iam]'), [js('Android.link()'), js('dlg.textContent')])
# the sheet has to be on the glass too, not only in the page: count the dark pixels of its letters
def seen():
    im = Image.open(io.BytesIO(adb('exec-out', 'screencap', '-p', raw=True))).convert('L'); w, h = im.size; return sum(im.crop((0, h // 3, w, h)).histogram()[:60]) > 2000
t0 = time.time(); ok('it is on the screen', wait(seen, 15), f'{time.time() - t0:.1f} s'); print('painted after', round(time.time() - t0, 1), 's'); shot('who')
light = lambda: js("matchMedia('(prefers-color-scheme: light)').matches")
sh('cmd uimode night yes'); time.sleep(3); ok('the question survives a change to dark mode', has('[data-iam]')); ok('the page hears about dark mode', light() is False, light())
sh('cmd uimode night no'); time.sleep(3); ok('and about light mode', light() is True, light())
js('window.old=1'); sh('settings put system font_scale 1.15'); time.sleep(5); attach()
ok('the phone started the screen again', js('window.old') is None); ok('the question is still there', has('[data-iam]'), js('Android.link()'))
sh('settings put system font_scale 1.0'); time.sleep(5); attach()
js("[...document.querySelectorAll('[data-iam]')].find(b=>b.textContent.includes('Deepak')).click()"); ok('the group is there', has('.pay') and js("$('#ttl').textContent") == 'Goa trip'); ok('Deepak pays Arun 1,800', '1,800' in js("document.querySelector('.pay').textContent"), js("document.querySelector('.pay').textContent")); time.sleep(1); shot('settle')
click('[data-qr]'); ok('QR code', has('.qr svg')); time.sleep(1); shot('qr'); click('[data-copy]'); time.sleep(1); ok('no payment app on this phone is explained', js("(()=>{const r=Android.openUpi('upi://pay?pa=arun@okbank&am=1.00');return typeof r==='boolean'})()")); ok('only payment links go out', js("Android.openUpi('https://example.com')") is False); time.sleep(2); sh('input keyevent 4') if P not in top() else None; time.sleep(1); js('closeD()')

# sharing
def chooser(n):
    ok(n, wait(lambda: re.search('Chooser|Resolver|intentresolver', top())), top()); time.sleep(2); shot(n.split()[0]); sh('uiautomator dump /sdcard/u.xml'); t = sh('cat /sdcard/u.xml'); sh('input keyevent 4'); time.sleep(1); wait(lambda: P in top()); return t
js('shareSheet()'); click('[data-sendlink]'); t = chooser('text share screen'); ok('it offers the message', 'Goa trip' in t)
js("ST.kind='awards';story()"); time.sleep(2); shot('card'); click('[data-pic]'); t = chooser('picture share screen'); ok('the app does not offer itself', 'text="Split"' not in t); js('closeD()')
ok('back in the app', P in top(), top())

# adding a spend, closing the app, opening it again
js("entry()"); [click(f'[data-n="{k}"]') for k in '350']; click('[data-save]'); ok('spend added', js("live(G().spends).length") == 4); time.sleep(1); shot('added')
sh(f'am force-stop {P}'); time.sleep(1); sh(f'am start -W -n {P}/.MainActivity'); attach(); ok('data is kept', has('.gc') and js("live(S.groups[0].spends).length") == 4)
sh(f"am start -W -a android.intent.action.VIEW -d '{LINK}' {P}/.MainActivity"); ok('a link while the app is open', wait(lambda: 'already have' in (js("$('#toast').textContent") or '')), js("$('#toast').textContent"))
sh('input keyevent 4'); time.sleep(1); ok('back goes to the groups', js('tab') == 'groups', js('tab')); js('wheel()'); time.sleep(1); click('[data-spin]') if js("!!document.querySelector('[data-spin]')") else None; ok('the wheel stops on a name', wait(lambda: 'today!' in js("$('#wr').textContent"))); shot('wheel'); sh('input keyevent 4'); time.sleep(1); ok('back closes the sheet', js('dlg.open') is False); sh('input keyevent 4'); time.sleep(1); ok('back leaves the app', P not in top(), top())
print('LOG', [x[:200] for x in adb('logcat', '-d').splitlines() if 'FATAL' in x or ('AndroidRuntime' in x and 'looperzone' in x)][:5])
print('FAILED', bad) if bad else print('all fine'); sys.exit(1 if bad else 0)
