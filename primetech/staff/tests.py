from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse


class InstructorProfileTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            email='instructor@example.com',
            password='StrongPass123',
            first_name='Ada',
            last_name='Lovelace',
            role='staff',
        )

    def test_staff_can_view_and_update_profile(self):
        self.client.force_login(self.user)

        response = self.client.get(reverse('staff:profile'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Instructor Profile')

        response = self.client.post(reverse('staff:profile'), {
            'first_name': 'Ada',
            'last_name': 'Byron',
            'phone_number': '+254700000000',
            'nationality': 'Kenyan',
            'gender': 'female',
            'bio': 'Teaching software engineering.',
        })

        self.assertRedirects(response, reverse('staff:profile'))
        self.user.refresh_from_db()
        self.assertEqual(self.user.last_name, 'Byron')
        self.assertEqual(self.user.bio, 'Teaching software engineering.')
