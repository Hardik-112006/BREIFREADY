"""Email delivery helper for password recovery (uses Resend when configured, logs in dev)."""

import json
import logging
import urllib.error
import urllib.request

from app.core.config import get_settings

logger = logging.getLogger(__name__)


def send_password_reset_email(to_email: str, reset_url: str) -> None:
    """Send a password reset link via Resend API when configured, otherwise log it for dev."""
    settings = get_settings()
    api_key = (settings.RESEND_API_KEY or "").strip()
    if not api_key:
        if settings.APP_ENV == "production":  # a reset link in the logs would open the account
            logger.warning("Password reset email not sent: RESEND_API_KEY is not set.")
            return
        logger.info("Password reset link for %s: %s", to_email, reset_url)
        return

    payload = json.dumps(
        {
            "from": "BriefReady <onboarding@resend.dev>",
            "to": [to_email],
            "subject": "Reset your BriefReady password",
            "html": (
                f"<p>We received a request to reset your BriefReady password.</p>"
                f"<p><a href=\"{reset_url}\">Reset your password</a></p>"
                f"<p>This link expires in {settings.RESET_TOKEN_EXPIRE_MINUTES} minutes. "
                f"If you did not request this, you can safely ignore this email.</p>"
            ),
        }
    ).encode("utf-8")

    req = urllib.request.Request(
        "https://api.resend.com/emails",
        data=payload,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            if resp.status >= 400:
                logger.warning("Resend returned status %s for %s", resp.status, to_email)
    except (urllib.error.URLError, TimeoutError) as exc:
        logger.warning("Failed to send password reset email to %s: %s", to_email, exc)
