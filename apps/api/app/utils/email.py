import logging

logger = logging.getLogger(__name__)

def send_invite_email(email: str, token: str):
    """
    Mocks sending an invitation email by logging the link.
    """
    invite_url = f"http://localhost:8000/invites/{token}/accept"
    logger.info(f"EMAIL SENT TO {email}: Join your team here: {invite_url}")
    return True
