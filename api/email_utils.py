import os
import requests
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(__file__), '.env'))

# SendGrid Configuration
SENDGRID_API_KEY = os.getenv("SENDGRID_API_KEY", "")
SENDGRID_API_URL = "https://api.sendgrid.com/v3/mail/send"

# Default sender (must be verified in SendGrid)
DEFAULT_FROM_EMAIL = os.getenv("FROM_EMAIL", "info@teloxlife.com")
DEFAULT_FROM_NAME = os.getenv("FROM_NAME", "TeloxLife")

# Approved senders
SENDER_VERIFICATION = os.getenv("SENDER_VERIFICATION", "info@teloxlife.com")
SENDER_INVITE = os.getenv("SENDER_INVITE", "info@teloxlife.com")
SENDER_PASSWORD_RESET = os.getenv("SENDER_PASSWORD_RESET", "info@teloxlife.com")
SENDER_ADMIN = os.getenv("SENDER_ADMIN", "info@teloxlife.com")
SENDER_DEFAULT = os.getenv("SENDER_DEFAULT", "info@teloxlife.com")


def _send_via_sendgrid(from_email: str, to_email: str, subject: str, html_body: str, content_type: str = "html") -> bool:
    """Send email via SendGrid API."""
    if not SENDGRID_API_KEY:
        print("Error: SENDGRID_API_KEY not configured")
        return False

    try:
        payload = {
            "personalizations": [
                {
                    "to": [{"email": to_email}],
                    "subject": subject
                }
            ],
            "from": {
                "email": from_email,
                "name": DEFAULT_FROM_NAME
            },
            "content": [
                {
                    "type": "text/html" if content_type == "html" else "text/plain",
                    "value": html_body
                }
            ],
            "tracking_settings": {
                "subscription_tracking": {
                    "enable": False
                }
            }
        }

        headers = {
            "Authorization": f"Bearer {SENDGRID_API_KEY}",
            "Content-Type": "application/json"
        }

        resp = requests.post(SENDGRID_API_URL, json=payload, headers=headers, timeout=15)
        if resp.status_code in (200, 201, 202):
            return True
        else:
            print(f"SendGrid error: {resp.status_code} - {resp.text}")
            return False
    except Exception as e:
        print(f"Error sending email via SendGrid: {e}")
        return False


def _send_via_sendgrid_fallback(to_email: str, subject: str, html_body: str, content_type: str = "html") -> bool:
    """Fallback: try the old Mail Manager API if SendGrid fails."""
    mail_api_url = os.getenv("MAIL_API_URL", "")
    if not mail_api_url:
        return False

    try:
        payload = {
            "sender": DEFAULT_FROM_EMAIL,
            "recipient": to_email,
            "subject": subject,
            "body": html_body,
            "content_type": content_type
        }
        resp = requests.post(
            mail_api_url,
            json=payload,
            headers={"X-Internal-Key": os.getenv("WALLET_API_KEY", "")} if os.getenv("WALLET_API_KEY") else {},
            timeout=10,
        )
        return resp.status_code == 200
    except Exception:
        return False


def send_email(to_email: str, subject: str, body: str, sender: str = None, content_type: str = "html") -> bool:
    """Send generic email using default sender."""
    from_email = sender or DEFAULT_FROM_EMAIL
    if _send_via_sendgrid(from_email, to_email, subject, body, content_type):
        return True
    return _send_via_sendgrid_fallback(to_email, subject, body, content_type)


def send_email_verification(to_email: str, code: str) -> bool:
    """Send email verification code."""
    subject = "Verify your TeloxLife Email"
    body = f"""
    <html>
    <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
        <div style="max-width: 500px; margin: 0 auto; padding: 20px;">
            <h2 style="color: #D4AF37;">TeloxLife Email Verification</h2>
            <p>Your verification code is:</p>
            <div style="background: #f5f5f5; padding: 15px; text-align: center; border-radius: 8px; margin: 20px 0;">
                <span style="font-size: 24px; font-weight: bold; letter-spacing: 5px; color: #333;">{code}</span>
            </div>
            <p>This code expires in 10 minutes.</p>
            <p style="color: #888; font-size: 0.85rem;">If you did not request this, please ignore this email.</p>
            <hr style="border: 1px solid #eee; margin: 20px 0;">
            <p style="color: #888; font-size: 0.8rem;">TeloxLife | Los Angeles, CA</p>
        </div>
    </body>
    </html>
    """
    return send_email(to_email, subject, body, sender=SENDER_VERIFICATION)


def send_password_reset_email(to_email: str, code: str) -> bool:
    """Send password reset code."""
    subject = "TeloxLife Password Reset"
    body = f"""
    <html>
    <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
        <div style="max-width: 500px; margin: 0 auto; padding: 20px;">
            <h2 style="color: #D4AF37;">Password Reset Request</h2>
            <p>Your password reset code is:</p>
            <div style="background: #f5f5f5; padding: 15px; text-align: center; border-radius: 8px; margin: 20px 0;">
                <span style="font-size: 24px; font-weight: bold; letter-spacing: 5px; color: #333;">{code}</span>
            </div>
            <p>This code expires in 15 minutes.</p>
            <p>If you did not request a password reset, please ignore this email and your password will remain unchanged.</p>
            <hr style="border: 1px solid #eee; margin: 20px 0;">
            <p style="color: #888; font-size: 0.8rem;">TeloxLife | Los Angeles, CA</p>
        </div>
    </body>
    </html>
    """
    return send_email(to_email, subject, body, sender=SENDER_PASSWORD_RESET)


def send_invitation_email(to_email: str, registration_link: str, inviter_name: str) -> bool:
    """Send network invitation email."""
    subject = f"{inviter_name} invited you to join TeloxLife"
    body = f"""
    <html>
    <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
        <div style="max-width: 500px; margin: 0 auto; padding: 20px;">
            <h2 style="color: #D4AF37;">You're Invited to TeloxLife!</h2>
            <p><strong>{inviter_name}</strong> has invited you to join TeloxLife — a wellness biotechnology platform.</p>
            <p>Click the button below to verify your email and complete registration:</p>
            <div style="text-align: center; margin: 30px 0;">
                <a href="{registration_link}" style="background: #D4AF37; color: #000; padding: 12px 30px; text-decoration: none; border-radius: 8px; font-weight: bold;">Complete Registration</a>
            </div>
            <p style="color: #888; font-size: 0.85rem;">If you did not expect this invitation, please ignore this email.</p>
            <hr style="border: 1px solid #eee; margin: 20px 0;">
            <p style="color: #888; font-size: 0.8rem;">TeloxLife | Los Angeles, CA</p>
        </div>
    </body>
    </html>
    """
    return send_email(to_email, subject, body, sender=SENDER_INVITE)
