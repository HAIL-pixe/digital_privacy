# digital_privacy — Website Description

## 1. Overview

**digital_privacy** (Digital Privacy Guardian) is a web-based **Digital Privacy Protection System**
with an integrated **Telegram monitoring module**. It helps people protect their
digital privacy online: a user can report a privacy-incident case, monitor
authorized public Telegram groups and channels for harmful content (text,
photos, and videos), receive a notification, review the incident themselves,
and prepare a removal-report document to submit to the platform.

The website has two protection capabilities:

1. **Internet Content Protection** — users manage privacy cases and analyze
   independently sourced, consented test content (text, image, video).
2. **Telegram Content Protection** — a Telegram bot monitors public groups and
   channels where the bot is an authorized member, records message references,
   notifies the affected user, and helps prepare removal reports.

## 2. Problem It Solves

Private photos, videos, personal information, and harmful messages are
increasingly shared on websites and messaging platforms without the affected
person's consent. Victims often do not know where the content appeared, how to
document it, or how to report it. This system gives them one central place to
create a case, watch registered Telegram sources, get alerted, and prepare a
proper removal request — instead of dealing with everything manually.

## 3. Aim and Objectives

- Let users securely register, log in, and manage their own privacy cases.
- Monitor **authorized public** Telegram groups/channels through the Telegram
  Bot API for text, photo, and video messages.
- Record only the message reference and limited metadata (content type, time,
  source) — never copies of private content.
- Notify the user when a relevant event is recorded, and require **human
  review** before anything is treated as harmful.
- Generate a removal-report draft the user can review and submit themselves
  through Telegram's own reporting mechanism, then track its status.
- Provide text/image/video analysis demos on **independent, consented test
  datasets only**, kept separate from Telegram data.

## 4. Target Users

- **People affected by privacy harm** (e.g. non-consensual sharing, harassment,
  doxxing) who need to document an incident and request removal.
- **Group/channel administrators** who permit the bot in their public
  group/channel for a practicum demonstration.
- **The student/developer and reviewers** demonstrating the system.

## 5. Website Pages

| Page | Purpose |
|---|---|
| Landing page | Explains the two protection capabilities and invites registration |
| Register / Login | Secure account creation and login (hashed passwords) |
| Dashboard | Counts of cases, active Telegram sources, new events, draft reports; recent notifications |
| Submit a Case | Create a case: title, category, description, platform, content type, message reference |
| My Cases / Case Detail | List and view the user's cases and linked Telegram events |
| Telegram Integration | Bot connection status; register/activate authorized public groups and channels |
| Telegram Events | Recorded text/photo/video references; filter by status; human-review actions; link an event to a case and generate a report |
| Removal Reports | Draft reports, download as text, and track status (draft → ready → submitted → under_review → removed/rejected) |
| Text Analysis Demo | Heuristic analysis of consented sample text (kept separate from Telegram) |

## 6. How It Works (Workflow)

1. The user creates an account and submits a **case** describing the incident.
2. The user adds the **Digital Privacy Guardian bot** to a public Telegram
   group/channel (with permission) and registers that source on the website.
3. When a text, photo, or video message appears in a registered source, the
   bot sends an update to the Flask server (webhook, or polling in local
   development). The system validates the webhook secret, checks that the
   source is registered, and removes duplicate updates.
4. An **event** is recorded as a reference + metadata with status `new`. The
   system does **not** automatically label it harmful.
5. The affected user is **notified** (in-app, and by Telegram DM if they
   started the bot) and reviews the event: `under_review`, `potential_harm`,
   `not_harmful`, or `reported`.
6. For a confirmed incident, the user links the event to their case and the
   system **generates a removal-report draft**. The user reviews it and submits
   it themselves via Telegram; the website only tracks the outcome status.

## 7. Telegram Integration Design

- **Method:** Telegram Bot API via HTTPS (no scraping, no bypassing access
  controls). A public group/channel is only visible if the bot is a member and
  permitted to receive its messages — for groups the bot needs administrator
  rights or BotFather privacy mode disabled.
- **Delivery:** webhooks (`POST /telegram/webhook`, secret-header verified) for
  the deployed app; `getUpdates` polling for local development.
- **Monitored content:** text messages, photos, and videos — stored only as a
  message reference (e.g. `https://t.me/<group>/<id>`) plus content type.
- **Response:** detect (record event) → notify the user → human review →
  prepare removal report → track status.

## 8. AI Analysis and Compliance

Telegram's API terms restrict using Telegram-obtained data for AI/ML training
or inference. Therefore the AI modules (text detector, image hash matcher,
video frame analyzer) run **only on independently sourced, consented datasets**
for demonstration, and Telegram content is never downloaded or passed to them.
Every Telegram incident is decided by a human reviewer.

## 9. Database

MySQL database `digital_privacy_protection` with tables: `users`, `cases`,
`telegram_sources`, `telegram_events`, `telegram_reports`, and
`telegram_notifications`. SQLite is used as the default for a zero-setup local
demo. No table stores copies of Telegram photos/videos or full message text.

## 10. Technology Used

Python (Flask), MySQL / SQLite, HTML/CSS/JavaScript templates, Telegram Bot
API, Pillow/ImageHash and OpenCV (optional AI demo helpers), and standard
security practices (hashed passwords, session login, webhook secret,
environment-variable secrets in a git-ignored `.env`).

## 11. Expected Outcome

A working web application that helps people manage digital privacy incidents,
monitor authorized public Telegram content, receive notifications, and prepare
and track removal requests — with human review and platform rules respected
at every step.

## 12. Limitations and Future Work

- Only public groups/channels where the bot is an authorized member; private
  groups and automatic people-identification in photos are out of scope.
- The system prepares reports but cannot guarantee removal; Telegram decides.
- Future: additional platforms, richer consented-dataset classifiers, and an
  authorized Telegram client (Telethon) for broader public-source discovery,
  subject to Telegram's terms.
