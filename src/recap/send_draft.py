import html as html_lib
import re

import markdown as md_lib
import resend

from .models import EmailDraft
from .retry import call_with_retries

_SENDER = "onboarding@resend.dev"
_RAW_HTML_RE = re.compile(r"</?[A-Za-z][^>]*>|<!--.*?-->", re.DOTALL)
_UNSAFE_LINK_RE = re.compile(r"(\]\(\s*)(?:javascript|data|vbscript):", re.IGNORECASE)


def _escape_raw_html(markdown: str) -> str:
    """Keep Markdown formatting while preventing model output from adding HTML."""
    escaped = _RAW_HTML_RE.sub(lambda match: html_lib.escape(match.group(0)), markdown)
    return _UNSAFE_LINK_RE.sub(r"\1#", escaped)


def build_review_html(draft: EmailDraft) -> str:
    safe_markdown = _escape_raw_html(draft.markdown)
    rendered = md_lib.markdown(safe_markdown, extensions=["extra"])
    escaped_md = html_lib.escape(safe_markdown)
    return (
        "<h1>Preview del newsletter</h1>"
        f"{rendered}"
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
