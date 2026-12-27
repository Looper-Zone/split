# Split
Split bills with friends on trips and in shared rooms. Free, no ads, no login. The Android app has no internet permission.

- `src/split.js`: the maths, the link and merging. Tests: `node --test test/split.test.js`.
- `src/app.js`: the screens. Test in a browser: `python3 test/ui.py`.
- `src/looper.js`, `looper-theme.css`, `looper-ui.css`, `cat.js`, `when.js`: shared by all Looper Zone apps. After a change run `python3 build.py`.
- `web/`: the web app, copied to the website as `split/app/`. A friend's link opens there: the account is packed in the part after `#`, which browsers do not send to the server.
- `android/`: the Android app. Links open in it because the website has `.well-known/assetlinks.json` with the fingerprint of our signing key.
- Every push builds an APK (Actions > Build APK). To publish a new version, raise `versionCode` and `versionName` in `android/app/build.gradle` and `version` and `news` in `src/app.js`, then run the workflow by hand. A push to the `phone-test` branch tests the real app on an emulator.
- The QR code maker is by Kazuhiko Arase (MIT license, `src/qrcode.js`).
