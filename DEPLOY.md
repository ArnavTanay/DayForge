# DayForge: auth + deploy (do these in order)

## 1. Back up, then copy the new files
    git add -A && git commit -m "Backup before auth"
    git checkout -b auth
Unzip into D:\PYTHON\DayForge (replace files), then delete the old test page:
    git rm frontend/tasks.html

## 2. Local setup
Add to backend/.env (Supabase -> Project Settings -> API Keys / Data API):
    SUPABASE_URL=https://YOUR-REF.supabase.co
    SUPABASE_PUBLISHABLE_KEY=sb_publishable_...
NEVER use the secret / service_role key here: this value is sent to the browser.

    pip install -r requirements.txt
    alembic upgrade head      # DELETES all existing tasks and goals
    uvicorn app.main:app --reload --app-dir backend --port 8003
Open http://127.0.0.1:8003 (port 5500 / http.server is no longer needed).

## 3. Email (required, or strangers cannot sign up)
Supabase's built-in mailer only sends to your own team.
- Google account: turn on 2-Step Verification, create an App Password.
- Supabase -> Authentication -> Emails -> SMTP Settings -> Enable custom SMTP:
  host smtp.gmail.com, port 465, username and sender = your Gmail,
  password = the App Password.
- Authentication -> Sign In / Providers -> Email: "Confirm email" ON,
  minimum password length 8.
- Authentication -> URL Configuration -> Redirect URLs: add http://127.0.0.1:8003

## 4. Push
    git add -A && git commit -m "Add Supabase auth and deploy setup"
    git checkout main && git merge auth && git push

## 5. Render (free)
New -> Web Service -> connect ArnavTanay/DayForge, branch main.
- Runtime: Python 3
- Build command:  pip install -r requirements.txt
- Start command:  uvicorn app.main:app --app-dir backend --host 0.0.0.0 --port $PORT
- Instance type: Free
- Health check path: /health
Environment variables:
- PYTHON_VERSION = 3.13.1
- SUPABASE_URL, SUPABASE_PUBLISHABLE_KEY = same as .env
- DATABASE_URL = Supabase -> Connect -> **Session pooler** string
  (the direct db.xxx.supabase.co one is IPv6 and fails on Render)

## 6. After the first deploy
Supabase -> Authentication -> URL Configuration:
- Site URL = https://your-app.onrender.com
- Redirect URLs: add the same URL (keep the local one)

## 7. Release test (do not share the link until all pass)
1. Sign up with a second email (not on your Supabase team); the mail arrives.
2. Account A creates a task. Log out. Account B sees an empty list.
3. In B's browser console, with A's task id:
   const {data:{session}} = await sb.auth.getSession();
   (await fetch("/tasks/ID",{headers:{Authorization:"Bearer "+session.access_token}})).status
   Must print 404.
4. Open /tasks/ in a private window: 401.

## Known limits
- Free Render sleeps after about 15 idle minutes, so the first load is slow.
- Free Supabase projects can pause after a week of very low activity.
- No password reset yet. Notes live only in the browser. No goals screen yet.
