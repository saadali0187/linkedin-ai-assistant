# LinkedIn Auto-Post

Posts 2x/day to your LinkedIn feed via LinkedIn's official Share API (no
scraping, no bots that violate LinkedIn's terms, no unsolicited
auto-messaging). Each run asks Claude (`scripts/content_generator.py`) for a
fresh topic, headline, and caption in a senior-engineer voice, checked
against `state/design_history.json` so a topic never repeats. Each caption
ends with "Follow Saad Ali" (`FOLLOW_CTA`). Each post also gets a polished
image card generated automatically from that text (`scripts/generate_image.py`)
— a random dark/professional color palette plus one of several visual
layouts (glass card, abstract geometric, editorial typography, neon grid,
code editor, dashboard), so the color and layout are different every time
instead of one fixed template. If the Claude API call fails for any reason,
it falls back to the pre-written posts in `scripts/content_pool.py` so the
daily post never silently breaks.

Runs on GitHub Actions, so your PC doesn't need to be on.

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
If you'd rather not set this up, leave the secret unset — the workflow
falls back to the free pre-written post pool automatically.

### 4. Add GitHub repo secrets
In your repo: **Settings -> Secrets and variables -> Actions -> New repository secret**.
Add:
| Secret | Value |
|---|---|
| `LINKEDIN_ACCESS_TOKEN` | from step 3 |
| `LINKEDIN_PERSON_URN` | from step 3 |
| `ANTHROPIC_API_KEY` | from step 3b (optional) |

### 5. Enable the workflow
Go to the **Actions** tab of your repo and enable it if prompted. You can
also trigger it manually via **Run workflow** to test before waiting for the
schedule.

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

## Notes

- The LinkedIn posting here uses LinkedIn's own official API with your
  consent (OAuth), so it does not violate their terms the way scraping/browser
  bots would.
