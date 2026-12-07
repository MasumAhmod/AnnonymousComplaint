import os
import smtplib
from email.message import EmailMessage


def is_smtp_configured() -> bool:
    """Return True if required SMTP environment variables are set."""
    host = os.getenv("SMTP_HOST", "").strip()
    sender = os.getenv("SMTP_SENDER", "").strip()
    return bool(host and sender)


def send_email(to_email: str, subject: str, body: str) -> bool:
    """
    Send a plain-text email using SMTP environment variables.

    Returns True if sent successfully, or False if skipped / failed.
    """
    clean_recipient = (to_email or "").strip()
    if not clean_recipient or not is_smtp_configured():
        return False

    smtp_host = os.getenv("SMTP_HOST", "").strip()
    smtp_port = int(os.getenv("SMTP_PORT", "587").strip())
    smtp_user = os.getenv("SMTP_USERNAME", "").strip()
    smtp_password = os.getenv("SMTP_PASSWORD", "").strip()
    smtp_sender = os.getenv("SMTP_SENDER", "").strip()
    use_tls = os.getenv("SMTP_USE_TLS", "true").strip().lower() in ("1", "true", "yes")

    msg = EmailMessage()
    msg["From"] = smtp_sender
    msg["To"] = clean_recipient
    msg["Subject"] = subject
    msg.set_content(body)

    try:
        with smtplib.SMTP(smtp_host, smtp_port, timeout=10) as server:
            server.ehlo()
            if use_tls:
                server.starttls()
                server.ehlo()
            if smtp_user and smtp_password:
                server.login(smtp_user, smtp_password)
            server.send_message(msg)
        return True
    except Exception as exc:
        print(f"[email] Failed to send email to {clean_recipient}: {exc}")
        return False


def send_tracking_receipt(to_email: str, tracking_id: str, category_name: str) -> bool:
    """Send a tracking ID confirmation email for an anonymous grievance."""
    subject = f"MU Grievance Portal - Tracking ID: {tracking_id}"
    body = (
        "Hello,\n\n"
        "Your anonymous grievance has been recorded by the Metropolitan University Grievance Portal.\n\n"
        f"Tracking ID: {tracking_id}\n"
        f"Category: {category_name}\n"
        "Current Status: Pending\n\n"
        "Keep your Tracking ID safe to check status updates on the portal.\n"
        "No personal identity details are attached to this submission.\n\n"
        "Metropolitan University Grievance Portal"
    )
    return send_email(to_email=to_email, subject=subject, body=body)


def send_status_update(to_email: str, tracking_id: str, new_status: str) -> bool:
    """Notify a recipient when a grievance status changes (e.g., Pending -> Working on it -> Solved)."""
    subject = f"MU Grievance Update ({tracking_id}): {new_status}"
    body = (
        "Hello,\n\n"
        f"The status of grievance {tracking_id} has been updated.\n\n"
        f"New Status: {new_status}\n\n"
        "Visit the Track Status tab on the MU Grievance Portal with your Tracking ID for the latest state.\n\n"
        "Metropolitan University Grievance Portal"
    )
    return send_email(to_email=to_email, subject=subject, body=body)