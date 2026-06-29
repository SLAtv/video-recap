import html as html_lib

import resend

from .models import EmailDraft
from .retry import call_with_retries

_SENDER = "onboarding@resend.dev"


def build_review_html(draft: EmailDraft) -> str:
    escaped_md = html_lib.escape(draft.markdown)
    return (
        "<h1>Preview del newsletter</h1>"
        f"{draft.html}"
        "<hr>"
        "<h2>Markdown para copiar a Substack</h2>"
        f"<pre><code>{escaped_md}</code></pre>"
    )


def _send(payload: dict, *, api_key: str) -> str:
    resend.api_key = api_key
    resp = call_with_retries(lambda: resend.Emails.send(payload))
    return resp["id"]


def send_draft(
    draft: EmailDraft,
    *,
    to: str,
    api_key: str,
    sender: str = _SENDER,
) -> str:
    payload = {
        "from": sender,
        "to": [to],
        "subject": draft.subject,
        "html": build_review_html(draft),
    }
    return _send(payload, api_key=api_key)


def send_notice(
    subject: str,
    html_body: str,
    *,
    to: str,
    api_key: str,
    sender: str = _SENDER,
) -> str:
    payload = {"from": sender, "to": [to], "subject": subject, "html": html_body}
    return _send(payload, api_key=api_key)
