# Store release readiness — 30 November 2026

Status: **not ready for Google Play or the Apple App Store**. This is a code and operations audit, not a legal opinion or store approval.

## Verified

- Android App Bundle built from `lib/shell.dart` (49.5 MB), targets API 36, and its ARM64 libraries have 16 KB ELF alignment. The initial bundle was signed with `CN=Android Debug` and must not be uploaded. The build now fails fast until a private upload key is configured; no store-signed bundle exists yet.
- Backend tests: 62 passed, 7 skipped. Flutter shell tests and static analysis passed.
- Live HTTPS API is healthy. The S3 report bucket has all four public-access blocks enabled and default AES256 encryption. No bucket lifecycle rule was found.
- Birth records and reports are scoped by the guest owner's token; input schemas bound lengths and allowed values. The app supports in-app data export and deletion. The current summary implementation is deterministic and does not call OpenAI.
- Security hardening in this audit: same-scheme and same-host navigation in the Android WebView; `no-store` for API responses; `nosniff`, frame denial, no-referrer, HSTS and permission restrictions; production API docs disabled. The headers and `/docs` 404 were verified on the live HTTPS site after deployment. The Android change still requires a newly signed build.

## Release blockers

1. **Privacy notice and identity.** `/privacy` is 404, and Settings has no link to a public privacy policy. Supply the publisher's legal name, contact email, and a verified retention schedule. Publish an English and Hindi notice that covers names, birth date/time/place, optional gender and varna, chart results, PDFs, hosting/subprocessors, export, deletion, and guest-session loss. The notice must match the actual implementation. Fill in Google Play Data safety and Apple App Privacy from that verified data map. [Play user-data policy](https://support.google.com/googleplay/android-developer/answer/10144311), [Apple App Review Guidelines §5.1.1](https://developer.apple.com/app-store/review/guidelines/).
2. **Guest-data retention and recovery.** Guest tokens expire after 90 days, but the database has no inactive-user purge. If a token is lost, the user cannot reach or erase the records. Choose a retention period, record last activity, purge expired guests and their report objects, and test restore/deletion. Decide whether account recovery is needed before public launch.
3. **Backups and object lifecycle.** No Kundli-specific host timer or cron backup was found; external backups were not verified. Configure encrypted database backups, retention and a restore drill. Configure an S3 lifecycle rule as a backstop for orphaned PDFs. Re-run signed-URL expiry and deletion checks against real S3.
4. **Android signing.** Select the final application ID, create and safely back up a private upload key, then put `storeFile`, `storePassword`, `keyAlias`, and `keyPassword` in ignored `mobile/android/key.properties`. Build and inspect a signed AAB. Play App Signing is required for a new Play app. Earlier manually installed debug-signed APKs will not upgrade in place to a differently signed store build. [Android signing guide](https://developer.android.com/studio/publish/app-signing).
5. **Astrology reliability and licensing.** The production image includes pinned `vedic-calc`, which declares AGPL. The repository has no AGPL license notice or in-app source link. The domain-reviewed reference fixture test is skipped because no approved cases exist. Resolve license obligations with qualified advice or replace the engine, and have an independent domain reviewer approve calculation fixtures before advertising results as reliable. [GNU AGPL](https://www.gnu.org/licenses/agpl-3.0.en.html).
6. **iOS release.** No iOS archive, TestFlight run, or device acceptance was verified. Build and sign on a Mac with Xcode 26 or newer and the iOS 26 SDK; verify the app's actual iOS entry point (`main.dart` is the default), bundle ID, screenshots, privacy manifest and purchase-free guest flow. If the WebView shell is used for iOS instead, Apple's minimum-functionality rule 4.2 is a particular review risk. [Apple minimum SDK requirements](https://developer.apple.com/news/upcoming-requirements/?id=02032026a), [App Review Guidelines §4.2](https://developer.apple.com/app-store/review/guidelines/).
7. **Store operations.** Complete store descriptions, support and privacy URLs, age rating, screenshots, accessibility and Hindi/English device checks. If the Play developer account is a personal account created after 13 November 2023, run a closed test with at least 12 opted-in testers for 14 continuous days before applying for production access. [Play testing requirement](https://support.google.com/googleplay/android-developer/answer/14151465).

## Tests still needed before submission

- PostgreSQL integration tests (three skipped without a disposable database).
- S3 signed URL, privacy and deletion tests (three skipped without a disposable bucket).
- Independent astrology reference-case test (one skipped until reviewed fixtures exist).
- Android and iOS device acceptance: install, onboarding, both languages, person creation, comparison, report PDF, export, delete, offline/retry, background/return, accessibility and large text.
- Inspect final AAB certificate, package ID, version code, Play pre-launch report, and an Xcode 26/TestFlight archive. The current AAB is only a build proof.

## Data map for store forms (verify before submitting)

The service stores guest ID/token, names and birth details entered for multiple people (including birth place coordinates), optional gender and varna, generated chart facts, comparisons and PDFs. The app does not request device location, contacts, camera or microphone in the inspected release manifest. It uses AWS-hosted PostgreSQL/S3; GeoNames suggestions are bundled offline. No analytics, ads or OpenAI calls were found in the current runtime path. Review proxy/access logs, SDK transitive behavior, and exact store questionnaire definitions before answering “collected,” “shared,” or “location.”
