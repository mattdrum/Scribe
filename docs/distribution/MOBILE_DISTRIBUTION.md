# Mobile distribution: Android, iPhone and Apple

**Nothing here is released, submitted or published.** Matthew's rule: don't release until we're done.

## Android

### What CI builds (this PR)

The `android` job in `.github/workflows/viewer.yml` now also builds the **release APK and release AAB** (`cargo tauri android build --target aarch64`; with no format flag the pinned Tauri CLI 2.13 builds both).

- `scribe-android-release-unsigned`: the unsigned release APK and AAB, always uploaded.
- `Sign the Android release APK and AAB with the release key` runs `.github/scripts/android_release_sign.sh`. It signs the APK with `apksigner` and the AAB with `jarsigner`, verifies both, and writes `SHA256SUMS`. If any release-key secret is missing, it prints the missing secret *names* and exits 0, so CI stays green.
- `scribe-android-release-signed`: uploaded only when signing ran.

Placeholder secrets (GitHub > Settings > Secrets and variables > Actions):

- `ANDROID_RELEASE_KEYSTORE_B64`: base64 of the release keystore (`base64 -w0 upload-keystore.jks`)
- `ANDROID_RELEASE_KEYSTORE_PASSWORD`
- `ANDROID_RELEASE_KEY_ALIAS`
- `ANDROID_RELEASE_KEY_PASSWORD`

Matthew creates and keeps the release keystore himself. The private key never leaves his control except as a GitHub Actions secret he adds. It is separate from the disposable pre-alpha test key, and from the reusable test key proposed in draft PR #83 (`ANDROID_TEST_*`). Keep one stable release key: Android refuses an update signed with a different key.

Play App Signing: when uploading an AAB, Play can hold the app signing key and treat Matthew's key as the upload key. For the GitHub direct-download APK, the APK must be signed with the same key users already have installed, so decide before the first public APK whether the GitHub APK uses the upload key or the Play signing key. Recommended: use one key for both, i.e. let Play use Matthew's key as the app signing key if Play offers that choice, or publish the GitHub APK signed by the Play app signing key (downloaded from Play Console).

### Google Play route

1. Create a **personal Google Play developer account**: **$25, one-time**. Identity verification with a government ID.
2. Create the app (`org.scribe.viewer`) and complete the store listing, content rating, Data safety form (SCRIBE sends no data) and target API level checks.
3. **Closed testing: 12 testers for 14 days.** Personal accounts created after 13 November 2023 must run a closed test with at least 12 testers opted in continuously for 14 days before applying for production access. Recruit more than 12, because a tester who opts out stops counting. Google says the production-access review usually takes 7 days or less.
4. Upload the signed AAB to the closed track, then production.

### Offline EMCOM: keep the APK as a GitHub direct download

The signed release APK stays attached to GitHub releases as a direct download, so a team can copy it to phones over USB, a local network or a USB stick with no Play account and no internet at install time. The Play listing is an extra, not a replacement.

### Android developer verification goes global in 2027

Google's 19 November 2026 post says the global rollout of Android developer verification **begins in January 2027** with seven app stores (Google Play, Galaxy Store, Honor, Oppo, Xiaomi, Transsion, Vivo) and expands to all installation sources on certified Android devices over several months. Once enforced in a region, an app from an unregistered developer installs only through the power-user "advanced flow" (with a waiting period) or ADB. Apps whose developer has verified their identity and registered the package name install as before.

For SCRIBE this means: before 2027, register `org.scribe.viewer` and the release signing certificate with Google, either through Play Console (Play registers apps automatically) or the Android Developer Console for distribution outside Play. Registering needs identity verification. Check Google's current account options and any fee for distribution outside Play when registering. Keeping the GitHub APK usable offline after enforcement depends on this registration.

Sources: [Android Developers Blog, 19 Nov 2026](https://developer.android.com/blog/posts/android-developer-verification-2027), [Android developer verification](https://developer.android.com/developer-verification), [Play closed testing requirement](https://support.google.com/googleplay/android-developer/answer/14151465).

## iPhone / iPad: installable offline web app

The web editor on GitHub Pages (<https://mattdrum.github.io/Scribe/>) is an installable PWA:

- `web/manifest.webmanifest` has `display: standalone`, `id`, `start_url`, `scope` and PNG icons (192 and 512, plus maskable).
- The pages carry `apple-mobile-web-app-capable`, `mobile-web-app-capable`, `apple-mobile-web-app-title` and a 180 px `apple-touch-icon`.
- The service worker (`web/sw.js`) precaches every shipped asset at install, atomically, so an offline reload gets a matching JavaScript and WASM pair.
- The workspace app (`app/web`) gets the same home-screen tags, PNG manifest icons and those icons in its service worker cache.

On an iPhone: open the page in Safari, tap **Share**, then **Add to Home Screen**. Open it once while online so the service worker installs; after that it opens offline.

Verified in headless Chromium with Playwright (`web/smoke/pwa-offline.spec.js`): manifest and iPhone tags present, every shipped file precached, offline reload controlled by the service worker with no failed or external requests, samples readable offline. Not tested on a real iPhone or in Safari/WebKit.

## Apple App Store

**Deferred.** The Apple Developer Program costs **$99/year**, needs a Mac with Xcode to archive, and iOS signing. `app/README.md` notes iOS is configured only. Revisit when Matthew decides.
