# Deployment Guide (Free Tier: Render + Vercel)

This project deploys as two free services:

- **Backend** (FastAPI + LightGBM) → Render free Web Service, built from `backend/Dockerfile` via `render.yaml`
- **Frontend** (React + Vite static build) → Vercel Hobby (free)

Both connect to your GitHub repo and auto-deploy on every push to `main`.

---

## 1. Push the code to GitHub

The local `main` branch is clean and contains everything needed (model artifacts, `render.yaml`, CORS + port fixes). The remote still has an old commit, so a **force push** is required to replace it.

```powershell
# Check what the remote currently has (optional)
git ls-remote origin

# Verify commit authors and messages look correct
git log --format="%H %an <%ae>%n%B" -5
```

If the remote is reachable, push with force (this overwrites the old remote commit):

```powershell
git push --force origin main
```

> **Force-push warning:** this rewrites the remote `main` branch history. Safe here because you are the only contributor, but anyone else who cloned the repo would need to re-clone.

If `git ls-remote origin` returns `Repository not found`, fix that first:

- Repo deleted or renamed? Create it again at https://github.com/new with name `NestValues` (Public).
- Repo is private? Either make it public (Render/Vercel free tiers work best with public repos) or sign in with the GitHub account that owns it so Git Credential Manager can authenticate (`git push` will trigger a browser login).

---

## 2. Deploy the backend on Render

Render reads `render.yaml` (a "Blueprint") and creates the backend service automatically.

1. Go to https://render.com and sign up with your GitHub account.
2. In the dashboard click **New → Blueprint**.
3. Connect your `NestValues` repository.
4. Render shows the service from `render.yaml` (`nestvalue-backend`, Docker, free plan). Click **Apply**.
5. Because `FRONTEND_URL` is marked `sync: false`, Render asks for its value during setup. Enter your Vercel URL — it will be `https://<project-name>.vercel.app` (see step 3; if unsure, enter `https://nestvalues.vercel.app` and correct it later in step 4).
6. Wait for the Docker build to finish (~5–10 min the first time). Render emails you when it's live.
7. Your backend URL is: `https://nestvalue-backend.onrender.com`
8. Verify it works: open `https://nestvalue-backend.onrender.com/health` — expect `{"status":"ok"}`.

> **Free tier note:** the backend sleeps after 15 minutes without traffic. The first request after sleep takes ~1 minute. This is normal.

---

## 3. Deploy the frontend on Vercel

1. Go to https://vercel.com and sign up with the same GitHub account.
2. Click **Add New → Project**, then **Import** your `NestValues` repository.
3. Configure the project:
   - **Root Directory**: click *Edit* and set it to `frontend`
   - **Framework Preset**: Vite (auto-detected — leave as is)
   - Build and Install commands: leave defaults
4. Under **Environment Variables**, add:
   - **Name**: `VITE_API_BASE_URL`
   - **Value**: `https://nestvalue-backend.onrender.com` (your Render URL from step 2)
   - Environments: Production (and Preview if you like)
5. Click **Deploy**. Vercel builds the static site in ~1 minute.
6. Your frontend URL is shown on the success screen, e.g. `https://nestvalues.vercel.app`.

---

## 4. Connect frontend ↔ backend (CORS)

The backend only accepts API calls from the origin listed in `FRONTEND_URL`.

1. In Render → your `nestvalue-backend` service → **Environment** tab.
2. Set `FRONTEND_URL` to your exact Vercel URL, e.g. `https://nestvalues.vercel.app` — **no trailing slash**.
3. Save (Render redeploys automatically, or click **Manual Deploy → Deploy latest commit**).
4. Open your Vercel URL in a browser, run a price estimate, and check the browser console — there should be no CORS errors.

---

## 5. Verify the deployment

- Frontend loads: https://<your-frontend>.vercel.app
- Backend health: https://nestvalue-backend.onrender.com/health
- API docs: https://nestvalue-backend.onrender.com/docs
- End-to-end: fill the estimate form on the frontend and submit — you should get a price range.

---

## Troubleshooting

| Problem | Fix |
|---|---|
| First load is very slow (~1 min) | Normal — Render free tier cold start. Wait for it. |
| Render build fails | Open the service → **Logs** tab, look for the pip/Docker error, fix and push again. |
| `Repository not found` on push | See step 1 — repo missing, private, or wrong credentials. |
| CORS errors in browser console | `FRONTEND_URL` on Render must exactly match the Vercel URL (no trailing slash). Update it and redeploy. |
| Frontend shows errors / blank page | Check that `VITE_API_BASE_URL` was set **before** the Vercel build, and that Root Directory is `frontend`. Redeploy Vercel after fixing. |
| Backend `503`/timeout | The free instance is asleep or redeploying. Wait ~1 min and retry. |
| `npm run build` fails on Vercel | Open the deployment logs on Vercel, fix the TS/build error, push, and Vercel redeploys. |

---

## Redeploys

Both platforms watch the `main` branch. Any future `git push` triggers a new build automatically — no manual steps needed.
