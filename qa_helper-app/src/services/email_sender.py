from email.mime.text import MIMEText
from email.utils import formataddr
import smtplib
from urllib.parse import urlencode

from core.config import settings


def build_verification_link(token: str) -> str:
    """Build public verification link pointing to the frontend."""
    base = str(settings.frontend.base_url).rstrip("/")
    query = urlencode({"token": token})
    return f"{base}/verify-email?{query}"


def send_verification_email(to_email: str, token: str) -> None:
    """Send email verification link to user."""
    # ✅ If mail is disabled (dev mode), do nothing
    if not settings.mail.enabled:
        return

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
