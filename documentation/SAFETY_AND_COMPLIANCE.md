# Safety & Compliance Notes

## Telegram data ≠ AI training data
Telegram's API Terms restrict using data obtained through Telegram to train,
fine-tune, develop, enhance or deploy AI/ML models. Therefore this project:
- stores Telegram message **references/metadata only** (no text/media copies),
- never passes Telegram content to `models/text_detector.py`,
  `models/image_matcher.py` or `models/video_analyzer.py`,
- runs AI demos only on **independently sourced, consented test datasets**,
- requires **human review** before any removal report is prepared, and
- generates report *drafts* for the user to submit themselves — it never
  auto-submits reports to Telegram and never guarantees removal.

If your institution believes a specific processing is permitted, confirm the
applicable authorization/exception with Telegram first and document it.

## Privacy & security checklist
- [ ] Bot token + webhook secret only in `.env` (git-ignored), never in code/GitHub/frontend JS.
- [ ] `FLASK_SECRET_KEY` is a long random value in production.
- [ ] Deployed over HTTPS (required for webhooks).
- [ ] Only monitor groups/channels whose admins/participants have given permission
      for your practicum demo; use your own test group with harmless samples.
- [ ] Minimum retention: delete events/reports when a case is closed, per your policy.
- [ ] Evidence stays with the user; this app stores hashes/references only
      (`services/evidence_service.py`).
