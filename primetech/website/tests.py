from datetime import date

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from .models import Executive, RecentActivity, PartnershipApplication, Course, CourseCategory


class AboutPageTests(TestCase):
    def test_about_page_renders_executives_from_database(self):
        Executive.objects.create(
            name='Jane Doe',
            position='Program Director',
            bio='Leads the foundation programs.',
            image=SimpleUploadedFile(
                'jane.jpg',
                b'fake-image-content',
                content_type='image/jpeg',
            ),
        )

        response = self.client.get(reverse('about'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Jane Doe')
        self.assertContains(response, 'Program Director')


class HomePageTests(TestCase):
    def test_home_page_renders_recent_activities_from_database(self):
        RecentActivity.objects.create(
            title='Community Tech Workshop',
            description='Hosted a workshop for young learners.',
            activity_date=date(2025, 6, 10),
        )

        response = self.client.get(reverse('home'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Community Tech Workshop')
        self.assertContains(response, 'Hosted a workshop for young learners.')

    def test_home_page_shows_course_duration_and_category_filters(self):
        category = CourseCategory.objects.create(name='Digital Skills', slug='digital-skills')
        Course.objects.create(
            title='Python Basics',
            slug='python-basics',
            category=category,
            description='Build foundations in Python.',
            duration='6 Weeks',
            schedule='Weekly sessions',
            level='beginner',
            price='Free',
            is_active=True,
        )

        response = self.client.get(reverse('home'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '6 Weeks')
        self.assertContains(response, 'Digital Skills')
        self.assertContains(response, 'All Courses')


class PartnershipPageTests(TestCase):
    def test_partnership_form_submission_saves_application_and_shows_message(self):
        response = self.client.post(reverse('partnership'), {
            'full_name': 'Jane Muthoni',
            'email': 'jane@example.com',
            'phone_number': '+254712345678',
            'organization_name': 'PrimeTech Partners',
            'partnership_type': 'financial_support',
            'interested_in': 'education',
            'about_proposal': 'We would like to support youth digital skills training.',
        }, follow=True)

        self.assertEqual(response.status_code, 200)
        self.assertTrue(PartnershipApplication.objects.filter(email='jane@example.com').exists())
        self.assertContains(response, 'Thank you for your partnership enquiry')

    def test_partnership_form_ajax_submission_returns_field_errors(self):
        response = self.client.post(reverse('partnership'), {
            'full_name': '',
            'email': 'not-an-email',
            'phone_number': '',
            'organization_name': '',
            'partnership_type': '',
            'interested_in': '',
            'about_proposal': '',
        }, HTTP_X_REQUESTED_WITH='XMLHttpRequest')

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response['Content-Type'].split(';')[0], 'application/json')
        data = response.json()
        self.assertFalse(data['success'])
        self.assertIn('full_name', data['errors'])
        self.assertIn('email', data['errors'])
