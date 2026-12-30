# Deploy PayCore NG to GitHub + Render (~3 minutes, no Git CLI needed)

## Step 1: Upload to a new GitHub repository
1. Sign in at https://github.com/new
2. Repository name: `paycore-ng-sandbox` (Public or Private — Render supports both)
3. Click **Create repository**
4. Click **uploading an existing file**
5. Open `C:\Users\USER\.gemini\antigravity\scratch\paycoreng-live`, select **all files & folders** inside it (`app.js`, `boot.js`, `desk.js`, `shell.html`, `server.py`, `requirements.txt`, `Dockerfile`, `render.yaml`, `.gitignore`, `README.md`, `PayCoreNG_5D_Roles.csv`, `Phase3/`, `samples/`), drag them into GitHub, and click **Commit changes**.

## Step 2: Deploy free on Render
1. Go to https://render.com and sign in with **GitHub**.
2. Click **New + → Web Service** (or **New + → Blueprint** to auto-read `render.yaml`).
3. Select your `paycore-ng-sandbox` repository.
4. Confirm:
   - **Runtime:** Docker
   - **Instance Type:** Free
5. Click **Create Web Service** (builds in ~1–2 minutes).
6. Copy your live URL (`https://paycore-ng-sandbox.onrender.com` or similar) and paste it back into Antigravity so we can attach **`Launch Live Sandbox →`** and the **Demo Accounts** box to your portfolio at `https://oginni-analytics.web.app`!

## Notes
- Data is **100% synthetic** (`PAYCORE_HOME=/tmp/paycore_home`) and resets automatically whenever the free Render instance restarts.
- Free Render instances sleep after ~15 minutes idle and wake up in ~30–50 seconds on the first visit.
- Sandbox login password (changeable anytime via `DEMO_PASSWORD` env var on Render): `PayCoreDemo2026!`
