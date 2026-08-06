"""
Unit tests for student certificate generation and related views.
Run with: python manage.py test students.tests
"""
import uuid

from django.test import TestCase, Client, override_settings
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.utils import timezone

from website.models import Enrollment, Course
from courses.models import CourseMaterial, MaterialProgress, Assignment
from students.models import Certificate

User = get_user_model()


@override_settings(
    STATICFILES_STORAGE='django.contrib.staticfiles.storage.StaticFilesStorage',
    DEFAULT_FILE_STORAGE='django.core.files.storage.FileSystemStorage',
    CACHES={'default': {'BACKEND': 'django.core.cache.backends.dummy.DummyCache'}},
)
class CertificateTests(TestCase):
    def setUp(self):
        """Set up test data."""
        self.client = Client()

        # Create a student user (custom User uses email, not username)
        self.student = User.objects.create_user(
            email='student@test.com',
            password='testpass123',
            first_name='John',
            last_name='Doe',
            role='student',
        )

        # Create a course
        self.course = Course.objects.create(
            title='Test Python Course',
            slug='test-python-course',
            description='A test course',
            is_active=True,
        )

        # Create an enrollment (active)
        self.enrollment = Enrollment.objects.create(
            student=self.student,
            course=self.course,
            status='active',
        )

        # Create some course materials
        self.material1 = CourseMaterial.objects.create(
            course=self.course,
            title='Lesson 1',
            material_type='text',
            content='<p>Hello world</p>',
            is_published=True,
            order=1,
        )
        self.material2 = CourseMaterial.objects.create(
            course=self.course,
            title='Lesson 2',
            material_type='text',
            content='<p>Goodbye world</p>',
            is_published=True,
            order=2,
        )

        # Create an assignment
        self.assignment = Assignment.objects.create(
            course=self.course,
            title='Test Assignment',
            instructions='Do something',
            is_published=True,
            due_date=timezone.now() + timezone.timedelta(days=7),
        )

        # Login the student
        self.client.force_login(self.student)

    # ───────────────────────────────────────────────
    # 1. Model Tests
    # ───────────────────────────────────────────────
    def test_certificate_str(self):
        """Certificate __str__ returns expected format."""
        cert = Certificate.objects.create(enrollment=self.enrollment)
        self.assertIn('Certificate:', str(cert))
        self.assertIn('John Doe', str(cert))
        self.assertIn('Test Python Course', str(cert))

    def test_certificate_uuid_primary_key(self):
        """Certificate should have a UUID primary key."""
        cert = Certificate.objects.create(enrollment=self.enrollment)
        self.assertIsInstance(cert.id, uuid.UUID)

    def test_certificate_unique_enrollment(self):
        """Certificate should be one-to-one with enrollment."""
        Certificate.objects.create(enrollment=self.enrollment)
        with self.assertRaises(Exception):  # IntegrityError
            Certificate.objects.create(enrollment=self.enrollment)

    # ───────────────────────────────────────────────
    # 2. View: my_certificates
    # ───────────────────────────────────────────────
    def test_my_certificates_empty(self):
        """Page loads with no certificates."""
        response = self.client.get(reverse('students:my_certificates'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'students/certificates.html')
        self.assertContains(response, 'No certificates yet')

    def test_my_certificates_with_certificate(self):
        """Page shows certificate after creation."""
        Certificate.objects.create(enrollment=self.enrollment)
        response = self.client.get(reverse('students:my_certificates'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Test Python Course')
        self.assertContains(response, 'Download')
        self.assertContains(response, 'Report')

    def test_my_certificates_requires_login(self):
        """Anonymous users are redirected."""
        self.client.logout()
        response = self.client.get(reverse('students:my_certificates'))
        self.assertEqual(response.status_code, 302)  # redirect to login

    # ───────────────────────────────────────────────
    # 3. View: course_report
    # ───────────────────────────────────────────────
    def test_course_report_active_enrollment(self):
        """Report shows progress for active enrollment."""
        response = self.client.get(
            reverse('students:course_report', args=[self.course.id])
        )
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'students/course_report.html')
        self.assertContains(response, 'Test Python Course')
        self.assertContains(response, 'In Progress')
        self.assertContains(response, '0%')  # no materials completed

    def test_course_report_shows_assignments(self):
        """Report includes assignment table."""
        response = self.client.get(
            reverse('students:course_report', args=[self.course.id])
        )
        self.assertContains(response, 'Test Assignment')
        self.assertContains(response, 'Pending')

    def test_course_report_completed_with_certificate(self):
        """Completed course shows certificate download button when all requirements met."""
        from courses.models import Submission, Grade

        # Mark all materials complete
        for material in [self.material1, self.material2]:
            MaterialProgress.objects.create(
                student=self.student,
                material=material,
                completed=True,
            )

        # Submit assignment and grade it
        sub = Submission.objects.create(
            assignment=self.assignment,
            student=self.student,
            status='submitted',
        )
        Grade.objects.create(
            submission=sub,
            score=90.0,
            feedback='Good job',
            graded_by=self.student,
        )

        # Mark enrollment completed
        self.enrollment.status = 'completed'
        self.enrollment.save()

        response = self.client.get(
            reverse('students:course_report', args=[self.course.id])
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Download Certificate')
        self.assertContains(response, 'Done')

    def test_course_report_404_for_non_enrolled(self):
        """Student cannot view report for course they are not in."""
        other_course = Course.objects.create(
            title='Other Course',
            slug='other-course',
            is_active=True,
        )
        response = self.client.get(
            reverse('students:course_report', args=[other_course.id])
        )
        self.assertEqual(response.status_code, 404)

    # ───────────────────────────────────────────────
    # 4. View: download_certificate (PDF generation)
    # ───────────────────────────────────────────────
    def test_download_certificate_returns_pdf(self):
        """PDF download returns valid PDF bytes."""
        self.enrollment.status = 'completed'
        self.enrollment.save()
        cert = Certificate.objects.create(enrollment=self.enrollment)

        response = self.client.get(
            reverse('students:download_certificate', args=[cert.id])
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/pdf')
        self.assertIn('attachment', response['Content-Disposition'])
        self.assertIn('Certificate_test-python-course', response['Content-Disposition'])

        # Verify it looks like a PDF (starts with %PDF)
        content = b''.join(response.streaming_content) if hasattr(response, 'streaming_content') else response.content
        self.assertTrue(content.startswith(b'%PDF'))

    def test_download_certificate_wrong_student(self):
        """Student cannot download another student's certificate."""
        other_student = User.objects.create_user(
            email='other@test.com',
            password='pass123',
            first_name='Other',
            last_name='Student',
            role='student',
        )
        other_enrollment = Enrollment.objects.create(
            student=other_student,
            course=self.course,
            status='completed',
        )
        other_cert = Certificate.objects.create(enrollment=other_enrollment)

        response = self.client.get(
            reverse('students:download_certificate', args=[other_cert.id])
        )
        self.assertEqual(response.status_code, 404)

    # ───────────────────────────────────────────────
    # 5. View: verify_certificate (public page)
    # ───────────────────────────────────────────────
    def test_verify_certificate_public(self):
        """Verification page is public and shows certificate details."""
        self.enrollment.status = 'completed'
        self.enrollment.save()
        cert = Certificate.objects.create(enrollment=self.enrollment)

        # No login needed
        self.client.logout()
        response = self.client.get(
            reverse('students:verify_certificate', args=[cert.id])
        )
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'students/verify_certificate.html')
        self.assertContains(response, 'Valid Certificate')
        self.assertContains(response, 'John Doe')
        self.assertContains(response, 'Test Python Course')
        self.assertContains(response, str(cert.id))

    def test_verify_certificate_404_for_invalid_uuid(self):
        """Invalid certificate ID returns 404."""
        fake_uuid = uuid.uuid4()
        response = self.client.get(
            reverse('students:verify_certificate', args=[fake_uuid])
        )
        self.assertEqual(response.status_code, 404)

    # ───────────────────────────────────────────────
    # 6. Auto-creation helper
    # ───────────────────────────────────────────────
    def test_get_or_create_certificate_idempotent(self):
        """Calling _get_or_create_certificate twice returns same cert."""
        from students.views import _get_or_create_certificate

        self.enrollment.status = 'completed'
        self.enrollment.save()

        cert1 = _get_or_create_certificate(self.enrollment)
        cert2 = _get_or_create_certificate(self.enrollment)
        self.assertEqual(cert1.id, cert2.id)
        self.assertEqual(Certificate.objects.count(), 1)