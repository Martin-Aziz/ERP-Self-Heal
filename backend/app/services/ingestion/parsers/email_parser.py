from __future__ import annotations

from email import policy
from email.parser import BytesParser


def parse_eml_bytes(content: bytes) -> dict:
    msg = BytesParser(policy=policy.default).parsebytes(content)
    body = ""
    if msg.is_multipart():
        for part in msg.walk():
            ctype = part.get_content_type()
            if ctype == "text/plain":
                try:
                    body = part.get_content()
                except Exception:
                    body = ""
                break
    else:
        try:
            body = msg.get_content()
        except Exception:
            body = ""

    return {
        "message_id": msg.get("Message-ID"),
        "subject": msg.get("Subject"),
        "sender": msg.get("From"),
        "recipients": msg.get("To"),
        "sent_at": msg.get("Date"),
        "body_text": body,
    }
