import re
from html import unescape
from unittest.mock import patch
from urllib.parse import urlsplit

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse

from notifications.tasks import send_password_reset_email


User = get_user_model()


class PasswordResetFlowTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email='ada@example.com',
            password='Original-password-947!',
            first_name='Ada',
            last_name='Lovelace',
        )

    @patch('notifications.tasks.send_password_reset_email.delay')
    def test_password_reset_queues_only_user_id(self, enqueue):
        response = self.client.post(
            reverse('accounts:forgot_password'),
            {'email': self.user.email},
        )

        self.assertRedirects(response, reverse('accounts:password_reset_done'))
        enqueue.assert_called_once_with(self.user.pk)

    @patch('notifications.tasks.send_password_reset_email.delay')
    def test_unknown_email_uses_same_done_page_without_queueing(self, enqueue):
        response = self.client.post(
            reverse('accounts:forgot_password'),
            {'email': 'unknown@example.com'},
        )

        self.assertRedirects(response, reverse('accounts:password_reset_done'))
        enqueue.assert_not_called()

    @override_settings(
        EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend',
        SITE_URL='https://primetech.example',
    )
    def test_task_link_is_accepted_by_django_password_reset_view(self):
        send_password_reset_email.run(self.user.pk)

        self.assertEqual(len(mail.outbox), 1)
        html_message = mail.outbox[0].alternatives[0][0]
        match = re.search(r'href="([^"]+)"', html_message)
        self.assertIsNotNone(match)

        reset_path = urlsplit(unescape(match.group(1))).path
        response = self.client.get(reset_path, follow=True)
        self.assertTrue(response.context['validlink'])

        new_password = 'New-unique-password-583!'
        response = self.client.post(
            response.request['PATH_INFO'],
            {
                'new_password1': new_password,
                'new_password2': new_password,
            },
            follow=True,
        )

        self.assertRedirects(response, reverse('accounts:password_reset_complete'))
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(new_password))
