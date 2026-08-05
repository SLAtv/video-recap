import recap.send_draft as sd
from recap.models import EmailDraft

DRAFT = EmailDraft(
    subject="¿Vale la pena la IA local?",
    markdown="Tremendo **debate** sobre IA.",
    html="<p>Tremendo <strong>debate</strong> sobre IA.</p>",
)


def test_build_review_html_includes_preview_and_raw_markdown():
    out = sd.build_review_html(DRAFT)
    assert "<strong>debate</strong>" in out          # preview renderizado
    assert "Tremendo **debate** sobre IA." in out      # markdown crudo para copiar
    assert "<pre" in out                               # el markdown va en bloque


def test_build_review_html_escapes_markdown_block():
    draft = EmailDraft(subject="s", markdown="<script>x</script>", html="<p>ok</p>")
    out = sd.build_review_html(draft)
    assert "&lt;script&gt;" in out  # el markdown crudo va escapado, no ejecutable


def test_build_review_html_blocks_unsafe_link_schemes():
    draft = EmailDraft(subject="s", markdown="[link](javascript:alert(1))", html="")
    out = sd.build_review_html(draft)
    assert "javascript:" not in out


def test_send_draft_calls_resend_with_payload(monkeypatch):
    captured = {}

    def fake_send(payload):
        captured["payload"] = payload
        return {"id": "email_123"}

    monkeypatch.setattr(sd.resend.Emails, "send", staticmethod(fake_send))

    msg_id = sd.send_draft(DRAFT, to="me@example.com", api_key="rk")
    assert msg_id == "email_123"
    p = captured["payload"]
    assert p["from"] == "onboarding@resend.dev"
    assert p["to"] == ["me@example.com"]
    assert p["subject"] == "¿Vale la pena la IA local?"
    assert "<strong>debate</strong>" in p["html"]
    assert sd.resend.api_key == "rk"


def test_send_notice_sends_plain_message(monkeypatch):
    captured = {}
    monkeypatch.setattr(sd.resend.Emails, "send",
                        staticmethod(lambda payload: captured.update(payload) or {"id": "n1"}))

    msg_id = sd.send_notice("Falló algo", "<p>error</p>", to="me@example.com", api_key="rk")
    assert msg_id == "n1"
    assert captured["subject"] == "Falló algo"
    assert captured["html"] == "<p>error</p>"
