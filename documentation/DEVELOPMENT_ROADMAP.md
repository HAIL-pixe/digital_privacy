# Development Roadmap (10 weeks)

| Week | Task | Status in this repo |
|---|---|---|
| 1 | Requirements, architecture, ERD | ✅ `documentation/`, `database/schema.sql` |
| 2 | Flask, MySQL, authentication | ✅ `app.py`, `routes/auth.py`, `services/db.py` (SQLite default, MySQL supported) |
| 3 | Dashboard + case management | ✅ `templates/dashboard.html`, `routes/cases.py` |
| 4 | AI text analysis (permitted datasets) | ✅ `models/text_detector.py` baseline + demo page |
| 5 | Image matching & video processing | ✅ `models/image_matcher.py`, `models/video_analyzer.py` (optional deps) |
| 6 | Telegram Bot API integration | ✅ `services/telegram_service.py`, `services/telegram_ingestion.py`, webhook + polling |
| 7 | Telegram events & notifications | ✅ `routes/telegram.py`, `services/notification_service.py` |
| 8 | Removal report generation | ✅ `services/report_generator.py`, `routes/removal.py` |
| 9 | Security testing & bug fixing | ✅ `tests/test_telegram_flow.py` |
| 10 | Final demonstration & documentation | ✅ this README + `documentation/` |

## Safe development steps
1. Run locally on SQLite first; test the full flow with `python -m unittest discover -s tests -v`.
2. Create your **own** test group/channel, add your bot, register it as a source.
3. Test with harmless sample text/photo/video and the scenarios in README §Testing.
4. Switch to MySQL (`DB_ENGINE=mysql`, import `database/schema.sql`) for the practicum write-up.
5. Deploy behind HTTPS, register the webhook, re-test invalid-secret + duplicate cases.
