import os
import smtplib
from email.message import EmailMessage


def send_email(to_email: str, subject: str, body: str) -> str:
    host = os.getenv("SMTP_HOST", "")
    if not host:
        return "skipped"

    port = int(os.getenv("SMTP_PORT", "587"))
    user = os.getenv("SMTP_USER", "")
    password = os.getenv("SMTP_PASSWORD", "")
    from_email = os.getenv("SMTP_FROM", user or "noreply@example.com")

    message = EmailMessage()
    message["From"] = from_email
    message["To"] = to_email
    message["Subject"] = subject
    message.set_content(body)

    with smtplib.SMTP(host, port) as smtp:
        smtp.starttls()
        if user:
            smtp.login(user, password)
        smtp.send_message(message)

    return "sent"
