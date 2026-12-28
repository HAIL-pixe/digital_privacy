# digital_privacy — Digital Privacy Guardian

AI-Powered Digital Privacy Protection & Harmful Content Removal Assistance,
extended with **Telegram integration** for authorized public groups/channels.
Monitor text / photos / videos → detect & notify → human review → prepare
removal reports. (Practicum spec: *Telegram Integration Design*, medium difficulty.)

> ⚠️ **Safety design (read first):** Telegram Bot API data must not be used to
> train/run AI/ML models. This app therefore stores Telegram **message
> references + metadata only**, never downloads Telegram media/text for AI,
> never auto-classifies anything as harmful, and only *drafts* removal reports
> for the user to submit themselves. See `documentation/SAFETY_AND_COMPLIANCE.md`.

## Features
- Flask web app with registration/login, dashboard, and case management
- Telegram sources management (register/activate public groups & channels where
  your bot is a member)
- Webhook receiver (`POST /telegram/webhook`, secret-verified) **and** a
  `getUpdates` polling script for local development
- Event ingestion with de-duplication, content-type detection (text/photo/video),
  unregistered-source filtering, and owner notifications (in-app + optional bot DM)
- Human-review workflow: `new → under_review → potential_harm / not_harmful / reported`
- Removal-report generator + status tracking (`draft → ready → submitted → under_review → removed/rejected`), downloadable as `.txt`
- Independent AI demos (heuristic text baseline, image hashing, video stub) kept
  **separate** from Telegram data
- MySQL schema (`database/schema.sql`) for the practicum; SQLite by default so
  anyone can demo it instantly

## Architecture
```
User ──► Flask Web Application ──► MySQL (or SQLite demo)
            │   ├── Cases, Auth, Dashboard
Telegram ──► Bot API ──► POST /telegram/webhook ──► Ingestion service
(public group/        (or scripts/poll_updates.py)   │  validate secret · dedupe
 channel, bot member)                                 │  registered source only
                                                    ▼
                              Events (reference + metadata) ──► Human review
                                                    │                │
                              In-app (+ Telegram) notification ◄───┘
                                                    ▼
                              Removal Report Generator ──► user submits via
                              Telegram's own mechanism ──► status tracking
```
AI analysis (`models/`) operates only on independently sourced, consented
test data — never on Telegram-collected content.

## Quick start (local demo, SQLite)
```bash
git clone <your-repo-url> digital_privacy && cd digital_privacy
python -m venv venv
# Windows PowerShell: .\venv\Scripts\Activate.ps1   |   macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # Windows: copy .env.example .env
python app.py               # http://localhost:5000  (DB auto-created in instance/)
python -m unittest discover -s tests -v   # run the test suite
```
Register an account, then (optionally) connect Telegram below.

## MySQL deployment (practicum)
```bash
mysql -u root -p < database/schema.sql
```
Set in `.env`: `DB_ENGINE=mysql`, `DB_HOST`, `DB_PORT`, `DB_USER`,
`DB_PASSWORD`, `DB_NAME=digital_privacy_protection` — then `python app.py`.

## Telegram setup
1. In Telegram, talk to **@BotFather** → `/newbot` → name it e.g.
   *Digital Privacy Guardian* (`DigitalPrivacyGuardianBot` if available).
   Copy the token into `.env` as `TELEGRAM_BOT_TOKEN`, set a random
   `TELEGRAM_WEBHOOK_SECRET`. **Never commit `.env`.**
2. Verify: `python scripts/check_bot.py`
3. Add the bot to your public group/channel (admin, or disable privacy mode in
   BotFather for groups) and get its chat ID (send a message, then read
   `getUpdates`/`scripts/poll_updates.py` output).
4. In the app: **Telegram → Register source** (chat ID, title, type, optional username).
5. Receive updates — pick one:
   - *Local dev:* `python scripts/poll_updates.py`
   - *Deployed:* expose the app over public HTTPS, then
     `python scripts/set_webhook.py --url https://YOUR-DOMAIN/telegram/webhook`
6. Send a test text/photo/video in the group → see it under **Telegram Events**,
   review it, link it to a case, and download a draft removal report.
   (For bot DM alerts, users must first message the bot with `/start`.)

## Testing plan (covered by `tests/test_telegram_flow.py`)
| Scenario | Expected |
|---|---|
| Bot receives text / photo / video | Event reference recorded, correct content type |
| Unregistered group | Event ignored |
| Duplicate Telegram update | Not stored twice |
| Invalid webhook secret | 403 rejected |
| Potential incident | `review_status='new'` — human review required |
| User notification | In-app notification created |
| Removal report | Draft generated, downloadable, status trackable |

Demo only in your own test group/channel with harmless samples and participants'
permission.

## Project structure
```
digital_privacy/
├── app.py                  # app factory, dashboard, /health
├── config.py               # env-based config
├── requirements.txt
├── .env.example            # copy to .env — never commit .env
├── models/                 # text_detector, image_matcher, video_analyzer (consented data only)
├── routes/                 # auth, cases, telegram, removal, analysis
├── services/               # db, telegram_service, telegram_ingestion,
│                           # notification_service, report_generator, evidence_service
├── templates/              # dashboard, cases, telegram, telegram_events, removal_requests…
├── static/                 # css/js
├── database/schema.sql     # full MySQL schema (users, cases, telegram_*)
├── scripts/                # check_bot.py, set_webhook.py, poll_updates.py
├── tests/                  # unittest suite (no network / no real bot needed)
└── documentation/          # TELEGRAM_INTEGRATION, SAFETY_AND_COMPLIANCE, DEVELOPMENT_ROADMAP
```

## Publishing to GitHub (new public repo)
This project was generated as a zip. To publish:
1. Go to <https://github.com/new> → Repository name: `digital_privacy` → **Public** → Create (don't add a README/.gitignore — this zip already has them).
2. Unzip `digital_privacy.zip`, then:
   ```bash
   cd digital_privacy
   git init && git add . && git commit -m "digital_privacy: Digital Privacy Guardian with Telegram integration"
   git branch -M main
   git remote add origin https://github.com/<YOUR-USERNAME>/digital_privacy.git
   git push -u origin main
   ```
   (`.env` is git-ignored — double-check `git status` shows no `.env` before pushing.)

## Roadmap
Weeks 1–10: see `documentation/DEVELOPMENT_ROADMAP.md`.
