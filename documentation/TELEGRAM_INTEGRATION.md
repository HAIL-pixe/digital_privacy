# Telegram Integration — Design & Setup

## Access reality check
| Telegram source | Method | Access |
|---|---|---|
| Public group | Bot added to the group (admin, or privacy mode disabled for ordinary messages) | Authorized messages only |
| Public channel | Bot added as member | Channel posts the bot is permitted to receive |
| Public group the bot is **not** in | — | **Not** automatically readable via Bot API |
| Private group | Explicit membership + permission | Out of initial scope |

The Bot API is **not** a universal search engine. This system never bypasses
Telegram's access controls.

## Receiving updates
- **Webhooks (final app):** `POST /telegram/webhook`, secret header
  `X-Telegram-Bot-Api-Secret-Token` verified with `hmac.compare_digest`.
  Register with `python scripts/set_webhook.py --url https://YOUR-DOMAIN/telegram/webhook`
  (needs a public HTTPS endpoint; use a tunnel only for local demos).
- **getUpdates polling (local dev):** `python scripts/poll_updates.py` — same
  ingestion pipeline. Webhooks and getUpdates are mutually exclusive.

Allowed updates: `message`, `channel_post`, `edited_channel_post`, `edited_message`.

## Ingestion rules (`services/telegram_ingestion.py`)
1. Source must be registered + active, else the update is ignored (HTTP 200).
2. Duplicate `update_id` → ignored (pre-check + `UNIQUE` constraint).
3. Content type detected: `text` / `photo` / `video` / `document` / `other`.
4. Only a **message reference + metadata** is stored (`https://t.me/<username>/<id>`
   when the chat has a username, else `telegram:<chat_id>:<message_id>`).
   **Message text and media are never downloaded or stored.**
5. Every event starts as `review_status='new'` — nothing is auto-classified.
   A human sets `under_review` → `potential_harm` / `not_harmful` / `reported`.
6. The source owner gets an in-app notification; a Telegram DM is also sent
   **only if** that user previously pressed `/start` with the bot (bots cannot
   initiate private chats) and saved their Telegram chat ID on their profile.

## How does content get matched to a user?
It doesn't — automatically. The user registers a source and/or creates a case
with a message reference. The system never identifies people in photos or
assumes a person in an image is the reporting user.

## Database (MySQL, `database/schema.sql`)
`users`, `cases` (existing) + `telegram_sources`, `telegram_events`,
`telegram_reports`, `telegram_notifications` exactly as in the spec ERD,
plus two documented extensions: `telegram_sources.username`,
`telegram_reports.report_text`. With `DB_ENGINE=sqlite` (default) the app
creates equivalent tables itself for a zero-setup demo.
