# 🟠 MACRO PULSE — Vercel Deployment

## Deploy in 5 Minutes

### Step 1: Create a GitHub Repository

1. Go to **https://github.com/new**
2. Name it `macro-pulse` (or whatever you like)
3. Set it to **Public** (or Private — both work)
4. Click **Create repository**

### Step 2: Upload These Files to GitHub

**Easiest way (drag & drop):**

1. On your new repo page, click **"uploading an existing file"** link
2. Drag ALL these files and folders into the upload area:
   ```
   api/
     data.py
     curve.py
   public/
     index.html
   vercel.json
   requirements.txt
   ```
3. Click **Commit changes**

**Make sure the folder structure looks like this on GitHub:**
```
your-repo/
├── api/
│   ├── data.py        ← Serverless functions (fetch FRED data)
│   └── curve.py       ← Yield curve endpoint
├── public/
│   └── index.html     ← The dashboard
├── vercel.json        ← Vercel config
├── requirements.txt   ← Python packages
└── README.md          ← This file
```

### Step 3: Connect to Vercel

1. Go to **https://vercel.com** and sign up with your GitHub account
2. Click **"Add New Project"**
3. Find and select your `macro-pulse` repository
4. Vercel will auto-detect the settings from `vercel.json`
5. **IMPORTANT — Before clicking Deploy**, click **"Environment Variables"** and add:

   | Name | Value |
   |------|-------|
   | `FRED_API_KEY` | `paste-your-fred-api-key-here` |

6. Click **Deploy**

### Step 4: Done! 🎉

Vercel will give you a URL like:
```
https://macro-pulse-xxxxx.vercel.app
```

That's your live dashboard! Share it with anyone.

---

## How It Works

```
Browser loads index.html
    ↓
JavaScript calls /api/data (Vercel serverless function)
    ↓
Python function fetches from FRED API (key stored as secret env var)
    ↓
Applies transforms (YoY%, MoM diff)
    ↓
Returns JSON → Dashboard renders
```

- Your FRED API key is **never exposed** to the browser
- Vercel caches responses for 2 hours (so FRED isn't hammered)
- Free tier: 100GB bandwidth/month, plenty for a dashboard

---

## Updating

**To update the dashboard design**: Edit `public/index.html` on GitHub → Vercel auto-deploys

**To update Fed Voice quotes**: Edit the `renderFedVoice()` function in `index.html`

**To add new series**: Add to the `SERIES` dict in `api/data.py`

---

## Troubleshooting

| Problem | Fix |
|---------|-----|
| "FRED_API_KEY not set" | Go to Vercel dashboard → Settings → Environment Variables → Add it |
| Blank page / loading forever | Check Vercel Function Logs (dashboard → Deployments → Functions) |
| Data looks stale | Vercel caches for 2h. Wait, or redeploy to clear cache |
| 500 error | Check that `api/data.py` is in the `api/` folder (not root) |

---

## Cost

**$0/month** on Vercel's free Hobby plan:
- 100GB bandwidth
- 100 hours serverless function execution
- Automatic HTTPS
- Custom domain support (optional)
