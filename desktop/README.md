# Career-Luv Desktop

Electron shell for the existing Career-Luv Next.js dashboard. This first phase does not duplicate frontend pages, API services, authentication, or backend functionality.

## Requirements

- Node.js 20.9 or newer (use the same supported Node version as the frontend)
- npm
- The repository's frontend dependencies installed

## Run locally

From this directory:

```bash
npm install
npm run dev
```

The launcher first checks `http://localhost:3000`. If a dashboard is already responding there, it reuses that server. Otherwise, it starts the Next.js dashboard from `../frontend` on port 3000, waits for it to respond, and then opens Electron. When Electron exits, a dashboard process started by this launcher is stopped; a dashboard that was already running is left untouched.

## Dashboard URL

The desktop shell reads `CAREER_LUV_DASHBOARD_URL`.

- Development default: `http://localhost:3000`
- Packaged app default: `http://localhost:3000` until the production dashboard URL is configured.

For a production build, set `CAREER_LUV_DASHBOARD_URL` to the deployed HTTPS dashboard URL in the environment used to launch the build/app. Do not put secrets in this variable. We will set the real URL after the dashboard hosting URL is finalized.

The dashboard continues to call the existing FastAPI backend using its current API configuration. Electron does not bypass browser CORS or cookie rules; production authentication must be verified against the actual dashboard and API origins before release.

## Build installers

Run on the target operating system:

```bash
npm run dist:mac
npm run dist:win
npm run dist:linux
```

Build output is written to `desktop/release/`. Native installers should be built on their respective operating systems (or a supported CI runner).

## Security notes

- Node integration is disabled.
- Context isolation, sandboxing, and web security are enabled.
- The preload script exposes no Node APIs.
- Navigation is restricted to the configured dashboard origin; HTTPS links to other sites open in the system browser.

This is an online desktop wrapper. It requires network access to the dashboard and API.
