"""
Utility functions for creating notifications and triggering emails.
"""
from django.core.cache import cache
from .models import Notification


def queue_notification_email_resend(notification):
    """Persist the resend state before queueing a task and roll it back if queueing fails."""
    previous_state = notification.email_sent
    notification.email_sent = False
    notification.save(update_fields=['email_sent'])

    try:
        from .tasks import send_notification_email
        send_notification_email.delay(notification.id)
    except Exception:
        notification.email_sent = previous_state
        notification.save(update_fields=['email_sent'])
        raise


def create_notification(recipient, notification_type, title, message, send_email=True):
    """Create an in-app notification and optionally queue an email."""
    notification = Notification.objects.create(
        recipient=recipient,
        notification_type=notification_type,
        title=title,
        message=message,
    )

    # Invalidate cached unread count for this user
    cache.delete(f'unread_notif_count_{recipient.pk}')

    if send_email:
        from .tasks import send_notification_email
        send_notification_email.delay(notification.id)

    return notification
