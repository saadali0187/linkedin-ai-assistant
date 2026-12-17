# LinkedIn Auto-Post + Job Alert

Two independent automations, both using official/public APIs (no scraping,
no bots that violate LinkedIn's terms, no unsolicited auto-messaging):

1. **`post_linkedin.yml`** — posts 2x/day to your LinkedIn feed via LinkedIn's
   official Share API. Each run asks Claude (`scripts/content_generator.py`)
   for a fresh topic, headline, and caption in a senior-engineer voice,
   checked against `state/design_history.json` so a topic never repeats.
   Each caption ends with "Follow Saad Ali" (`FOLLOW_CTA`). Each post also
   gets a polished image card generated automatically from that text
   (`scripts/generate_image.py`) — a random dark/professional color palette
   plus one of several visual layouts (glass card, abstract geometric,
   editorial typography, neon grid, code editor, dashboard), so the color
   and layout are different every time instead of one fixed template. If the
   Claude API call fails for any reason, it falls back to the pre-written
   posts in `scripts/content_pool.py` so the daily post never silently
   breaks.
2. **`job_alert.yml`** — once a day, emails you a digest split into two
   sections: (a) Frontend Developer / JavaScript / HTML / CSS / C# / .NET /
   MS SQL jobs in Pakistan, and (b) camera/CCTV monitoring jobs, both in
   Pakistan and worldwide remote. Pulls from four sources: Jooble and
   RemoteOK and We Work Remotely (all free, no signup), plus optionally
   JSearch (via RapidAPI) which additionally surfaces LinkedIn/Indeed/
   Glassdoor/ZipRecruiter postings — JSearch needs a free `RAPIDAPI_KEY`
   since there's no key-less way to pull LinkedIn/Indeed listings short of
   scraping, which this project deliberately avoids. No auto-apply — you
   review the digest and apply (and send your own CV) yourself.

Both run on GitHub Actions, so your PC doesn't need to be on.

---

## Setup (one-time, ~20 minutes)

### 1. Push this folder to a new GitHub repo
```
git init
git add .
git commit -m "init"
gh repo create linkedin-ai-assistant --private --source=. --push
```
(or create the repo manually on github.com and push)

### 2. Create a LinkedIn app
1. Go to https://www.linkedin.com/developers/apps -> **Create app**.
2. Under **Products**, request:
   - **Sign In with LinkedIn using OpenID Connect**
   - **Share on LinkedIn**
   (Both are auto-approved instantly for personal use.)
3. Under **Auth**, add this redirect URL:
   `http://localhost:8080/callback`
4. Copy the **Client ID** and **Client Secret** from the Auth tab.

### 3. Get your access token (run locally, once)
```
cd scripts
pip install -r ../requirements.txt
set LINKEDIN_CLIENT_ID=your_client_id
set LINKEDIN_CLIENT_SECRET=your_client_secret
python get_linkedin_token.py
```
This opens your browser to log into LinkedIn and approve access, then prints
`LINKEDIN_ACCESS_TOKEN` and `LINKEDIN_PERSON_URN`. Copy both.

> The token expires after ~60 days — just re-run this script and update the
> GitHub secret when that happens.

### 3b. Get an Anthropic API key (for daily post content)
Sign up / log in at https://console.anthropic.com, create an API key, and
copy it. This powers the daily topic/headline/caption generation — usage is
tiny (one short request per post) so cost is a few cents a month at most.

### 4. Get a free Jooble API key
Sign up at https://jooble.org/api/about — takes a minute, gives you an API key
by email.

### 4b. (Optional) Get a free RapidAPI key for JSearch
To also pull in LinkedIn/Indeed/Glassdoor job postings, sign up at
https://rapidapi.com/letscrape-6bRBa3QguO5/api/jsearch and subscribe to the
free tier, then copy your RapidAPI key. Skip this if Jooble alone is enough.

### 5. Create a Gmail App Password
1. Turn on 2-Step Verification on your Google account (if not already on).
2. Go to https://myaccount.google.com/apppasswords and create an app password.
3. Use that (not your normal Gmail password) for `GMAIL_APP_PASSWORD`.

### 6. Add GitHub repo secrets
In your repo: **Settings -> Secrets and variables -> Actions -> New repository secret**.
Add:
| Secret | Value |
|---|---|
| `LINKEDIN_ACCESS_TOKEN` | from step 3 |
| `LINKEDIN_PERSON_URN` | from step 3 |
| `ANTHROPIC_API_KEY` | from step 3b |
| `JOOBLE_API_KEY` | from step 4 |
| `RAPIDAPI_KEY` | from step 4b (optional — leave unset to skip JSearch) |
| `GMAIL_ADDRESS` | your Gmail address |
| `GMAIL_APP_PASSWORD` | from step 5 |

### 7. Enable the workflows
Go to the **Actions** tab of your repo and enable workflows if prompted.
You can also trigger each one manually via **Run workflow** to test before
waiting for the schedule.

---

## Customizing

- **Post content**: generated fresh every run by `scripts/content_generator.py`
  — edit `SYSTEM_PROMPT` there to change voice, topic areas, or length. The
  follow call-to-action text lives in `FOLLOW_CTA` in `scripts/content_pool.py`
  (also the fallback post list if the Claude API call ever fails).
- **Post image branding**: `FOLLOW_TEXT` at the top of
  `scripts/generate_image.py` controls the signature line text. Colors are
  randomized per post (`_random_theme()`); layouts rotate through `CONCEPTS`.
- **Design history**: `state/design_history.json` tracks every topic,
  headline, and image layout already used, so Claude avoids repeating a
  topic and the image avoids repeating the last layout back-to-back.
- **Post times**: edit the `cron` lines in `.github/workflows/post_linkedin.yml`
  (times are in UTC; PKT = UTC+5).
- **Job search terms**: edit `JOB_KEYWORDS` / `JOB_LOCATIONS` (primary skills,
  used by Jooble/JSearch) and `CAMERA_JOB_KEYWORDS` / `CAMERA_JOB_LOCATIONS`
  (camera/CCTV monitoring) in `.github/workflows/job_alert.yml`. The
  `FRONTEND_MATCH_KEYWORDS` / `CAMERA_MATCH_KEYWORDS` variables in the same
  file control what counts as a relevant match on RemoteOK/We Work Remotely.

## Notes

- LinkedIn auto-apply bots (and auto-messaging bots) are against LinkedIn's
  terms and risk account bans — that's why this only does *alerts* (email),
  with applying left to you.
- The LinkedIn posting here uses LinkedIn's own official API with your
  consent (OAuth), so it does not violate their terms the way scraping/browser
  bots would.
