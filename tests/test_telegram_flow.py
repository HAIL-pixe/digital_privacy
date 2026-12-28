"""End-to-end tests for the spec's testing plan (no network, no real bot).
Run:  python -m unittest discover -s tests -v    (from the project root)
"""
import os, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app
from services import db
from services.report_generator import generate_removal_report


def make_update(update_id=1, chat_id=-100123, msg_id=42, kind="text", text="hello"):
    # Real Telegram updates always use the "message"/"channel_post" key —
    # the content type (text/photo/video) lives *inside* the message.
    msg = {"message_id": msg_id, "chat": {"id": chat_id, "title": "Test Group",
           "type": "supergroup", "username": "testgroup"}}
    if kind == "photo":
        msg["photo"] = [{"file_id": "x"}]
    elif kind == "video":
        msg["video"] = {"file_id": "y"}
    else:
        msg["text"] = text
    return {"update_id": update_id, "message": msg}


class TelegramFlowTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.app = create_app({
            "TESTING": True,
            "SECRET_KEY": "test-secret",
            "TELEGRAM_BOT_TOKEN": "test-token-not-real",
            "TELEGRAM_WEBHOOK_SECRET": "test-webhook-secret",
            "DB_ENGINE": "sqlite",
            "DATABASE_PATH": os.path.join(self.tmp, "test.db"),
        })
        self.client = self.app.test_client()
        with self.app.app_context():
            self.user_id = db.execute(
                "INSERT INTO users (full_name, email, password_hash) VALUES (?, ?, ?)",
                ("Test User", "test@example.com", "hash"),
            )
            db.execute(
                "INSERT INTO telegram_sources (user_id, chat_id, chat_title, chat_type, username, is_active) "
                "VALUES (?, ?, ?, ?, ?, 1)",
                (self.user_id, "-100123", "Test Group", "supergroup", "testgroup"),
            )
            self.case_id = db.execute(
                "INSERT INTO cases (user_id, title, category, description) VALUES (?, ?, ?, ?)",
                (self.user_id, "Test case", "Non-consensual sharing", "Shared without consent"),
            )

    def webhook(self, payload, secret="test-webhook-secret"):
        return self.client.post(
            "/telegram/webhook", json=payload,
            headers={"X-Telegram-Bot-Api-Secret-Token": secret},
        )

    def test_text_photo_video_recorded(self):
        for i, kind in enumerate(["text", "photo", "video"], start=1):
            r = self.webhook(make_update(update_id=i, msg_id=40 + i, kind=kind))
            self.assertEqual(r.status_code, 200)
            self.assertEqual(r.get_json()["status"], "created")
            self.assertEqual(r.get_json()["content_type"], kind)

    def test_duplicate_update_not_stored_twice(self):
        self.webhook(make_update(update_id=99))
        r = self.webhook(make_update(update_id=99))
        self.assertEqual(r.get_json()["status"], "duplicate")
        with self.app.app_context():
            n = db.fetch_one("SELECT COUNT(*) AS n FROM telegram_events WHERE update_id=99")["n"]
        self.assertEqual(n, 1)

    def test_unregistered_group_ignored(self):
        r = self.webhook(make_update(update_id=7, chat_id=-999999))
        self.assertEqual(r.get_json(), {"status": "ignored", "reason": "unregistered_source", "update_id": 7})

    def test_invalid_webhook_secret_rejected(self):
        r = self.webhook(make_update(), secret="wrong")
        self.assertEqual(r.status_code, 403)

    def test_event_starts_new_and_notification_created(self):
        self.webhook(make_update(update_id=5, kind="photo"))
        with self.app.app_context():
            ev = db.fetch_one("SELECT * FROM telegram_events WHERE update_id=5")
            self.assertEqual(ev["review_status"], "new")  # never auto-classified
            self.assertEqual(ev["message_reference"], "https://t.me/testgroup/42")
            note = db.fetch_one("SELECT * FROM telegram_notifications WHERE event_id=?", (ev["event_id"],))
            self.assertIsNotNone(note)

    def test_report_generation(self):
        text = generate_removal_report(
            {"case_id": self.case_id, "category": "Non-consensual sharing", "description": "d"},
            {"content_type": "photo", "message_reference": "https://t.me/testgroup/42"},
            {"chat_title": "Test Group"},
        )
        self.assertIn("CASE-%04d" % self.case_id, text)
        self.assertIn("Telegram Content Removal Request", text)

    def test_health(self):
        r = self.client.get("/health")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.get_json()["telegram_configured"])


if __name__ == "__main__":
    unittest.main()
