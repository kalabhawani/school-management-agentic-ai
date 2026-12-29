# Career-Luv banner assets

This folder contains the default local SVG banners used by the student home carousel.

- `ras-banner.svg` — RAS
- `upsc-banner.svg` — UPSC
- `bank-exam-banner.svg` — Bank exams
- `ssc-banner.svg` — SSC
- `railway-exam-banner.svg` — Railway exams
- `rajasthan-police-banner.svg` — Rajasthan Police exams

The student app selects a local banner by matching the Exam title. Keep the files in this folder and preserve the filenames when replacing the artwork.

Banner priority in the app:
1. A custom image URL saved in the Exam's `banner_url` field.
2. The matching local SVG in this folder.
3. The built-in Career-Luv fallback design for Exams without a matching local banner.

Use a wide landscape composition (approximately 2.3:1) for best results in the home carousel. The local assets are bundled with the student app, so they do not require a network connection.
