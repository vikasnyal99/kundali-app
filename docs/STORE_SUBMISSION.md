# KundliMilan store submission handoff

Use this document after the public privacy page is live and the final bundle IDs are confirmed. These are drafts for the India-only launch; review the final app binary and store forms before submission.

## Public URLs

- Privacy policy: `https://kundaliapi.vediho.com/privacy` (publisher: Vediho; privacy contact: `contact@vediho.com`).
- Support: use the publisher's verified contact address from the policy. Add a stable support page or URL in App Store Connect.
- Source and open-source notices: `https://github.com/vikasnyal99/kundali-app` and `docs/OPEN_SOURCE_NOTICES.md`.

## Store description draft

**English short description:** Save birth details, match Kundlis and compare candidates in English or Hindi.

**English full description:** KundliMilan helps you save birth details, view traditional Ashta Koota matching, compare multiple candidates with one person fixed, and create a PDF report. It uses Lahiri ayanamsa and shows calculation details and birth-time cautions. You can export or delete your data in Settings. The app is a cultural tool; a score does not predict relationship success. Talk openly and seek consent before entering anyone else's details.

**Hindi short description:** जन्म विवरण सहेजें, कुंडली मिलाएँ और उम्मीदवारों की तुलना करें।

**Hindi full description:** कुंडलीमिलान में जन्म विवरण सहेजें, पारंपरिक अष्टकूट मिलान देखें, एक व्यक्ति को स्थिर रखकर कई उम्मीदवारों की तुलना करें और PDF रिपोर्ट बनाएँ। इसमें लाहिड़ी अयनांश उपयोग होता है। गणना का विवरण और जन्म समय से जुड़ी सावधानियाँ दिखाई जाती हैं। सेटिंग्स से डेटा निर्यात या हटाया जा सकता है। गुण मिलान रिश्ते की सफलता की भविष्यवाणी नहीं है। किसी और का विवरण उसकी अनुमति से ही दर्ज करें।

## Privacy questionnaires: data map for review

| Data | App purpose | Linked to guest session? | Third-party handling |
| --- | --- | --- | --- |
| Guest identifier and token | Session, saved-data access | Yes | AWS hosting |
| Person name, birth date/time/place, coordinates, timezone, optional gender and Varna | Profiles and calculation | Yes | AWS hosting; no current runtime AI/analytics forwarding |
| Match results, comparisons, PDF reports | User-requested results | Yes | AWS hosting; private S3 PDFs with short signed URLs |
| IP address | Delivery, abuse prevention | Network request | AWS/network infrastructure; check final proxy logging |

Do not mark data as “not collected” just because it is user-entered or resides in a WebView. Check Google's exact Data safety categories and Apple's App Privacy definitions, especially whether entered birthplace coordinates count as Location or Other Data. There are no ads or analytics SDKs in the inspected runtime. Recheck the release bundle and transitive SDKs.

## Final submission checks

1. Publisher name and contact email shown on the live bilingual privacy page; link works from both mobile platforms and both languages.
2. Android final package ID, version code, upload certificate, Play App Signing, target SDK, 16 KB alignment, permissions, phone screenshots, tablet screenshots if supported, accessibility, Hindi/English device acceptance, and Play pre-launch report.
3. iOS bundle ID, Apple signing, Xcode 26/iOS 26 SDK archive, TestFlight run on real iPhone, App Privacy responses, screenshots, age rating, accessibility, and app review notes. The iOS entry point is the native Flutter app (`lib/main.dart`).
4. Test onboarding, person creation/edit/deletion, exact/approximate/unknown time, comparison, reports, export, total deletion, guest-session expiry, offline/retry, large text, screen reader and background/return on real devices.
5. Play Console account-specific testing requirement: if the developer account is a qualifying new personal account, complete the required closed test before production access.
