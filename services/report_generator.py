"""Removal-report generator. Produces a *draft template* for the user to
review and submit themselves — never auto-submits anything to Telegram."""
from datetime import date


def _case_ref(case):
    cid = (case or {}).get("case_id")
    return f"CASE-{int(cid):04d}" if cid else "CASE-XXXX"


def generate_removal_report(case, event=None, source=None):
    case = case or {}
    event = event or {}
    source = source or {}
    lines = [
        "Telegram Content Removal Request",
        "Subject: Request for Review and Removal of Content Shared Without Consent",
        "",
        "Dear Telegram Support Team,",
        "",
        "I am requesting a review of content that I believe has been shared "
        "without the affected person's consent.",
        "",
        f"Platform: Telegram",
        f"Group/Channel: {source.get('chat_title') or '[Public group or channel name]'}",
        f"Message URL: {case.get('message_reference') or event.get('message_reference') or '[Message link]'}",
        f"Content type: {(event.get('content_type') or case.get('content_type') or '[Photo / Video / Text]').title()}",
        f"Incident category: {case.get('category') or 'Non-consensual sharing'}",
        "",
        "Reason for reporting:",
        (case.get("description") or "The content appears to contain private or harmful "
         "material shared without the affected person's permission."),
        "",
        "I respectfully request that your team review the reported content under "
        "Telegram's applicable policies and take appropriate action if a violation "
        "is confirmed.",
        "",
        "Thank you for reviewing this report.",
        "",
        f"Case Reference: {_case_ref(case)}",
        f"Date: {date.today().isoformat()}",
        "",
        "--- Draft template only. Review before submitting through Telegram's "
        "own reporting mechanism. This is not a guarantee of removal. ---",
    ]
    return "\n".join(lines)
