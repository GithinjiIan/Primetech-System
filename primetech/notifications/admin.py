"""
Admin configuration for Notifications.
"""
from django.contrib import admin
from django.contrib import messages
from django.http import HttpResponseRedirect
from django.urls import reverse
from .models import Notification


def resend_selected_notification_emails(modeladmin, request, queryset):
    """Queue a resend for the selected notification emails."""
    count = 0
    for notification in queryset:
        try:
            from .utils import queue_notification_email_resend
            queue_notification_email_resend(notification)
            count += 1
        except Exception as exc:
            modeladmin.message_user(request, f'Failed to queue resend for {notification}: {exc}', level=messages.ERROR)

    if count:
        modeladmin.message_user(request, f'{count} notification email(s) queued for resend.', level=messages.SUCCESS)


resend_selected_notification_emails.short_description = 'Resend selected notification emails'


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('recipient', 'notification_type', 'title', 'is_read', 'email_sent', 'created_at')
    list_filter = ('notification_type', 'is_read', 'email_sent')
    search_fields = ('title', 'message', 'recipient__email')
    readonly_fields = ('created_at', 'read_at')
    ordering = ('-created_at',)
    actions = [resend_selected_notification_emails]

    def has_add_permission(self, request):
        return False  # Notifications are created programmatically
