from email import message_from_string

import pytest

from services import email_sender


def test_build_verification_link_contains_token_and_path():
    """
    build_verification_link should embed the token and point
    to the verify-email path (frontend or backend URL is fine).
    """
    token = "abc123"
    link = email_sender.build_verification_link(token)

    # We do not rely on concrete host/port, only on:
    # - verify-email path
    # - presence of the token in the URL.
    assert "verify-email" in link
    assert token in link


def test_send_verification_email_uses_smtp(monkeypatch):
    """
    send_verification_email should construct an email and send it
    via smtplib.SMTP. We patch SMTP with a dummy implementation
    and inspect the recorded arguments.
    """
    sent = {}

    class DummySMTP:
        """
        Dummy SMTP class that records calls instead of sending real emails.
        """

        def __init__(self, host, port):
            sent["host"] = host
            sent["port"] = port

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            # No cleanup needed
            pass

        def starttls(self):
            sent["tls"] = True

        def login(self, username, password):
            sent["login"] = (username, password)

        def sendmail(self, from_email, to_list, msg_str):
            sent["from"] = from_email
            sent["to"] = to_list
            sent["raw"] = msg_str

    # Patch smtplib.SMTP used inside email_sender module
    monkeypatch.setattr("services.email_sender.smtplib.SMTP", DummySMTP)

    # Set mail settings to predictable values
    email_sender.settings.mail.smtp_host = "smtp.test"
    email_sender.settings.mail.smtp_port = 2525
    email_sender.settings.mail.username = "user"
    email_sender.settings.mail.password = "pass"
    email_sender.settings.mail.use_tls = True
    email_sender.settings.mail.from_email = "no-reply@test"
    email_sender.settings.mail.from_name = "Test"

    # Call the function under test
    email_sender.send_verification_email("recipient@example.com", "token123")

    # Assert that our dummy SMTP recorded calls correctly
    assert sent["host"] == "smtp.test"
    assert sent["port"] == 2525
    assert sent["from"] == "no-reply@test"
    assert "recipient@example.com" in sent["to"]

    # Decode the MIME message and verify that token is present in the body.
    msg = message_from_string(sent["raw"])
    payload_bytes = msg.get_payload(decode=True)
    body = payload_bytes.decode("utf-8")

    assert "token123" in body
