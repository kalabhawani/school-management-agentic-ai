# Career-Luv Desktop

Electron desktop application containing the Next.js dashboard locally. The installer does not require a deployed frontend. It connects to the existing FastAPI backend and its configured database/storage services.

## Requirements

- Node.js 20.9 or newer
- npm

## Run in development

From this directory:

```bash
npm install
npm run dev
```

The development launcher reuses an existing dashboard on localhost:3000 or starts the Next.js development server from ../frontend.

## Build installers locally

Install frontend and desktop dependencies, then build on the matching operating system:

```bash
cd frontend && npm install
cd ../desktop && npm install
npm run dist:mac
npm run dist:win
```

The packaging script creates a Next.js standalone production build, copies its static assets into the standalone server folder, and packages that server with Electron. The installed app starts the dashboard on a loopback-only local port and shuts it down when the app exits.

The frontend API URL is compiled into the Next.js build. It defaults to:

```
https://school-management-agentic-ai.onrender.com
```

Override it with NEXT_PUBLIC_API_BASE_URL before building if the backend URL changes. This is a public API endpoint, not a secret.

## Build using GitHub Actions

The workflow `.github/workflows/career-luv-desktop.yml` runs on pushes to this branch when desktop/frontend files change, or manually via Actions → Build Career-Luv Desktop Installers → Run workflow.

It builds on native macOS and Windows runners and uploads:
- `career-luv-macos`: DMG and ZIP
- `career-luv-windows`: Windows setup EXE

Download the artifacts from the completed workflow run.

## Important

- No frontend hosting is required.
- The desktop app still requires internet access for the hosted API and remote file storage.
- macOS and Windows installers are built on their respective native runners.
- Node integration remains disabled; context isolation, sandboxing, and web security remain enabled.
