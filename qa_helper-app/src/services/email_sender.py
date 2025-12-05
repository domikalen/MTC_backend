from email.mime.text import MIMEText
from email.utils import formataddr
import smtplib

from core.config import settings


def build_verification_link(token: str) -> str:
    # For real deployment you probably want a separate public base URL.
    return f"http://localhost:{settings.run.port}/api/v1/auth/verify-email?token={token}"


def send_verification_email(to_email: str, token: str) -> None:
    """Send email verification link to user."""
    verify_link = build_verification_link(token)

    subject = "Confirm your email for QA Helper"
    body = (
        "Hello,\n\n"
        "Please confirm your email by clicking the link below:\n"
        f"{verify_link}\n\n"
        "If you did not register, you can ignore this message.\n"
    )

    msg = MIMEText(body, "plain", "utf-8")
    msg["Subject"] = subject
    msg["From"] = formataddr((settings.mail.from_name, settings.mail.from_email))
    msg["To"] = to_email

    with smtplib.SMTP(settings.mail.smtp_host, settings.mail.smtp_port) as server:
        if settings.mail.use_tls:
            server.starttls()
        if settings.mail.username and settings.mail.password:
            server.login(settings.mail.username, settings.mail.password)
        server.sendmail(settings.mail.from_email, [to_email], msg.as_string())
