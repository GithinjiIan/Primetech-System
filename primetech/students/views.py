"""
Student views: dashboard, enrolled courses, materials, sessions, submissions, profile.
"""
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth import get_user_model
from django import forms as django_forms
from django.core.paginator import Paginator
from django.http import FileResponse, Http404, HttpResponse
from django.utils import timezone
from django.views.decorators.clickjacking import xframe_options_sameorigin
from django.urls import reverse

from website.models import Enrollment, Course
from accounts.decorators import student_required
from notifications.models import Notification
from courses.models import (
    CourseMaterial, CourseSyllabus, ClassSession,
    Assignment, Submission, Grade, MaterialProgress,
)
from courses.forms import SubmissionForm
from .models import Certificate
from .cert_utils import generate_certificate_pdf
import re



User = get_user_model()

# Materials shown per page on the course_materials view
MATERIALS_PER_PAGE = 9

""" ========================CERTIFICATE GENERATION VIEWS ========================"""
def _get_or_create_certificate(enrollment):
    """Helper to auto-create a certificate for a completed enrollment."""
    cert, created = Certificate.objects.get_or_create(enrollment=enrollment)
    return cert


@student_required
def my_certificates(request):
    """List all certificates earned by the student."""
    certificates = Certificate.objects.filter(
        enrollment__student=request.user
    ).select_related('enrollment__course').order_by('-issued_at')

    return render(request, 'students/certificates.html', {
        'certificates': certificates,
    })


@student_required
def course_report(request, course_id):
    """Detailed course report: progress, assignments, grades, certificate."""
    course = get_object_or_404(Course, pk=course_id, is_active=True)
    enrollment = get_object_or_404(
        Enrollment, student=request.user, course=course
    )

    # Materials progress
    total_materials = CourseMaterial.objects.filter(
        course=course, is_published=True
    ).count()
    completed_materials = MaterialProgress.objects.filter(
        student=request.user,
        material__course=course,
        material__is_published=True,
        completed=True,
    ).count()
    progress_pct = int((completed_materials / total_materials) * 100) if total_materials else 0

    # Assignments with submissions & grades
    assignments = Assignment.objects.filter(
        course=course, is_published=True
    ).order_by('due_date')

    assignment_rows = []
    total_assignments = 0
    submitted_count = 0
    graded_count = 0
    for assignment in assignments:
        total_assignments += 1
        submission = Submission.objects.filter(
            assignment=assignment, student=request.user
        ).select_related('grade').first()
        grade = None
        if submission:
            submitted_count += 1
            try:
                grade = submission.grade
                if grade:
                    graded_count += 1
            except Grade.DoesNotExist:
                grade = None
        assignment_rows.append({
            'assignment': assignment,
            'submission': submission,
            'grade': grade,
        })

    # Completion requirements check
    all_materials_done = total_materials > 0 and completed_materials == total_materials
    all_assignments_submitted = total_assignments == 0 or submitted_count == total_assignments
    all_graded = total_assignments == 0 or graded_count == total_assignments
    is_eligible_for_certificate = (
        enrollment.status == 'completed'
        and all_materials_done
        and all_assignments_submitted
        and all_graded
    )

    completion_requirements = {
        'materials': {'done': completed_materials, 'total': total_materials, 'passed': all_materials_done},
        'assignments': {'done': submitted_count, 'total': total_assignments, 'passed': all_assignments_submitted},
        'grades': {'done': graded_count, 'total': total_assignments, 'passed': all_graded},
    }

    # Certificate — only create when fully eligible
    certificate = None
    if is_eligible_for_certificate:
        certificate = _get_or_create_certificate(enrollment)

    return render(request, 'students/course_report.html', {
        'course': course,
        'enrollment': enrollment,
        'total_materials': total_materials,
        'completed_materials': completed_materials,
        'progress_pct': progress_pct,
        'assignment_rows': assignment_rows,
        'certificate': certificate,
        'completion_date': certificate.issued_at.strftime('%B %d, %Y') if certificate else None,
        'is_completed': enrollment.status == 'completed',
        'is_eligible_for_certificate': is_eligible_for_certificate,
        'completion_requirements': completion_requirements,
    })


@student_required
def download_certificate(request, certificate_id):
    cert = get_object_or_404(Certificate, id=certificate_id, enrollment__student=request.user)
    verify_url = request.build_absolute_uri(reverse('students:verify_certificate', args=[cert.id]))
    
    pdf_bytes = generate_certificate_pdf(
        student_name=request.user.get_full_name(),
        course_name=cert.enrollment.course.title,
        completion_date=cert.issued_at.strftime('%B %d, %Y'),
        certificate_id=cert.id,
        verify_url=verify_url,
    )
    
    response = HttpResponse(pdf_bytes, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="Certificate_{cert.enrollment.course.slug}.pdf"'
    return response


def verify_certificate(request, certificate_id):
    """Public verification page (linked from QR code)."""
    cert = get_object_or_404(Certificate, id=certificate_id)
    enrollment = cert.enrollment

    context = {
        'valid': True,
        'student_name': enrollment.student.get_full_name(),
        'course_name': enrollment.course.title,
        'issued_at': cert.issued_at,
        'certificate_id': cert.id,
    }
    return render(request, 'students/verify_certificate.html', context)

""" ========================COURSE MATERIALS VIEWS ========================"""

def _published_modules(course):
    from django.db.models import Prefetch
    from courses.models import CourseModule
    return (
        CourseModule.objects
        .filter(course=course, is_published=True)
        .prefetch_related(
            Prefetch(
                'materials',
                queryset=CourseMaterial.objects
                    .filter(is_published=True)
                    .order_by('order', 'created_at'),
            )
        )
        .order_by('order', 'created_at')
    )


def _published_flat_materials(course):
    return (
        CourseMaterial.objects
        .filter(course=course, module__isnull=True, is_published=True)
        .order_by('order', 'created_at')
    )


def _completed_material_ids(student, course):
    return set(
        MaterialProgress.objects.filter(
            student=student,
            material__course=course,
            material__is_published=True,
            completed=True,
        ).values_list('material_id', flat=True)
    )


def _module_states(course, completed_ids):
    """Return modules with sequential lock state and completion counts."""
    flat_ids = list(_published_flat_materials(course).values_list('pk', flat=True))
    previous_complete = all(pk in completed_ids for pk in flat_ids)
    states = []

    for module in _published_modules(course):
        materials = list(module.materials.all())
        material_ids = [material.pk for material in materials]
        completed_count = sum(1 for pk in material_ids if pk in completed_ids)
        is_complete = bool(material_ids) and completed_count == len(material_ids)
        states.append({
            'module': module,
            'materials': materials,
            'is_locked': not previous_complete,
            'completed_count': completed_count,
            'total_count': len(material_ids),
            'is_complete': is_complete,
        })
        previous_complete = previous_complete and all(pk in completed_ids for pk in material_ids)

    return states


def _course_material_sequence(course):
    sequence = list(_published_flat_materials(course))
    for module in _published_modules(course):
        sequence.extend(list(module.materials.all()))
    return sequence


def _material_is_accessible(material, completed_ids):
    if material.module_id is None:
        return True

    flat_ids = list(_published_flat_materials(material.course).values_list('pk', flat=True))
    if not all(pk in completed_ids for pk in flat_ids):
        return False

    for state in _module_states(material.course, completed_ids):
        if state['module'].pk == material.module_id:
            return not state['is_locked']
    return False


def _video_embed_url(url):
    if not url:
        return None
    url = url.strip()
    youtube = re.search(r'(?:v=|/v/|youtu\.be/|shorts/)([\w-]{6,})', url)
    if youtube:
        return f'https://www.youtube.com/embed/{youtube.group(1)}'
    vimeo = re.search(r'vimeo\.com/(?:video/)?(\d+)', url)
    if vimeo:
        return f'https://player.vimeo.com/video/{vimeo.group(1)}'
    return url


def _split_html_pages(html, current_page):
    if not html:
        return None, 1, 1

    marker_pages = [part.strip() for part in re.split(r'<!--\s*page\s*-->', html, flags=re.IGNORECASE) if part.strip()]
    if len(marker_pages) > 1:
        pages = marker_pages
    else:
        parts = re.split(r'(</(?:p|h[1-6]|ul|ol|blockquote|pre|table|figure|div)>)', html, flags=re.IGNORECASE)
        tokens = []
        i = 0
        while i < len(parts):
            token = parts[i]
            if i + 1 < len(parts):
                token += parts[i + 1]
                i += 2
            else:
                i += 1
            if token.strip():
                tokens.append(token)

        pages = []
        current = ''
        for token in tokens:
            current_text = re.sub('<[^<]+?>', '', current)
            token_text = re.sub('<[^<]+?>', '', token)
            if current and len(current_text) + len(token_text) > 2400:
                pages.append(current)
                current = token
            else:
                current += token
        if current:
            pages.append(current)

    total_pages = max(len(pages), 1)
    current_page = max(1, min(current_page, total_pages))
    return pages[current_page - 1] if pages else html, total_pages, current_page


# ── Dashboard ────────────────────────────────────────────────────
@student_required
def student_dashboard(request):
    """Student dashboard: enrolled courses and notifications."""
    enrollments = Enrollment.objects.filter(
        student=request.user, status__in=['active', 'completed']
    ).select_related('course', 'course__category')

    notifications = Notification.objects.filter(
        recipient=request.user,
        is_archived=False,
    ).order_by('-created_at')[:10]

    enrolled_course_ids = enrollments.values_list('course_id', flat=True)
    pending_assignments = Assignment.objects.filter(
        course_id__in=enrolled_course_ids,
        is_published=True,
    ).exclude(submissions__student=request.user).count()

    completed_enrollments = enrollments.filter(status='completed')

    return render(request, 'students/dashboard.html', {
        'enrollments': enrollments,
        'completed_enrollments': completed_enrollments,
        'notifications': notifications,
        'pending_assignments': pending_assignments,
    })


@student_required
def student_notifications(request):
    """Student notification center page for current user's active notifications."""
    notifications = Notification.objects.filter(
        recipient=request.user,
        is_archived=False,
    ).order_by('-created_at')
    return render(request, 'students/notifications.html', {
        'notifications': notifications,
    })


@student_required
def student_notification_detail(request, pk):
    """Show a single notification detail and mark it as read."""
    notification = get_object_or_404(
        Notification,
        pk=pk,
        recipient=request.user,
        is_archived=False,
    )
    if not notification.is_read:
        notification.mark_as_read()
    return render(request, 'students/notification_detail.html', {
        'notification': notification,
    })


# ── My Courses (enrolled only) ────────────────────────────────────
@student_required
def my_courses(request):
    """Show ONLY the courses this student is enrolled in."""
    enrollments = Enrollment.objects.filter(
        student=request.user, status__in=['active', 'completed']
    ).select_related('course', 'course__category', 'course__assigned_instructor')

    for enrollment in enrollments:
        total = CourseMaterial.objects.filter(course=enrollment.course, is_published=True).count()
        completed = MaterialProgress.objects.filter(
            student=request.user,
            material__course=enrollment.course,
            completed=True,
        ).count()
        enrollment.total_materials = total
        enrollment.completed_materials = completed
        enrollment.progress_pct = int((completed / total) * 100) if total else 0

    return render(request, 'students/my_courses.html', {'enrollments': enrollments})


# ── Course Material Viewer ────────────────────────────────────────
@student_required
def course_materials(request, course_id):
    """
    View all published materials for an enrolled course, grouped by module.
      - Flat materials (module=NULL) are shown first.
      - Modules are shown in order, with their notes and grouped materials.
      - Course syllabus is shown as a collapsible section above the content.
      - Mark-as-complete POST action is supported.
    """
    course = get_object_or_404(Course, pk=course_id, is_active=True)
    enrollment = get_object_or_404(Enrollment, student=request.user, course=course, status__in=['active', 'completed'])

    # ── Handle mark-as-complete POST ────────────────────────────
    if request.method == 'POST':
        mat_id = request.POST.get('material_id')
        if mat_id:
            material = get_object_or_404(CourseMaterial, pk=mat_id, course=course)
            completed_ids = _completed_material_ids(request.user, course)
            if not _material_is_accessible(material, completed_ids):
                messages.warning(request, 'Complete the earlier module before marking this lesson complete.')
                return redirect('students:course_materials', course_id=course_id)
            progress, _ = MaterialProgress.objects.get_or_create(
                student=request.user,
                material=material,
            )
            progress.mark_complete()
            messages.success(request, f'"{material.title}" marked as complete.')
        return redirect('students:course_materials', course_id=course_id)

    flat_materials = list(_published_flat_materials(course))
    completed_ids = _completed_material_ids(request.user, course)
    module_states = _module_states(course, completed_ids)

    # ── Syllabus (may not exist yet) ─────────────────────────────
    try:
        syllabus = course.syllabus
    except CourseSyllabus.DoesNotExist:
        syllabus = None

    # ── Overall progress stats ───────────────────────────────────
    total_count = CourseMaterial.objects.filter(course=course, is_published=True).count()
    completed_count = len(completed_ids)
    progress_pct = int((completed_count / total_count) * 100) if total_count else 0

    return render(request, 'students/course_materials.html', {
        'course': course,
        'flat_materials': flat_materials,
        'module_states': module_states,
        'completed_ids': completed_ids,
        'enrollment': enrollment,
        'syllabus': syllabus,
        'total_count': total_count,
        'completed_count': completed_count,
        'progress_pct': progress_pct,
    })


# ── Single Material Detail ────────────────────────────────────────
@student_required
def material_detail(request, course_id, material_id):
    """View a single course material."""
    course = get_object_or_404(Course, pk=course_id, is_active=True)
    enrollment = get_object_or_404(Enrollment, student=request.user, course=course, status__in=['active', 'completed'])
    material = get_object_or_404(CourseMaterial, pk=material_id, course=course, is_published=True)
    completed_ids = _completed_material_ids(request.user, course)

    if not _material_is_accessible(material, completed_ids):
        messages.warning(request, 'Complete the earlier module before opening this lesson.')
        return redirect('students:course_materials', course_id=course_id)

    progress, _ = MaterialProgress.objects.get_or_create(student=request.user, material=material)

    # ── Previous / Next navigation ───────────────────────────────
    all_materials = _course_material_sequence(course)
    all_material_ids = [item.pk for item in all_materials]
    current_index = all_material_ids.index(material.pk) if material.pk in all_material_ids else -1
    prev_material_id = all_material_ids[current_index - 1] if current_index > 0 else None
    next_material_id = all_material_ids[current_index + 1] if current_index < len(all_material_ids) - 1 else None

    if request.method == 'POST' and enrollment.status == 'active':
        progress.mark_complete()
        
        # If this is the last material in the entire course sequence, mark enrollment as completed
        if not next_material_id:
            enrollment.status = 'completed'
            enrollment.save()
            messages.success(request, f'Congratulations! You have completed the course "{course.title}". Review your course report below.')
            return redirect('students:course_report', course_id=course_id)

        messages.success(request, f'"{material.title}" marked as complete!')
        # Go to next material if available, else back to list
        if next_material_id:
            return redirect('students:material_detail', course_id=course_id, material_id=next_material_id)
        return redirect('students:course_materials', course_id=course_id)

    # ── Server-side pagination for long text materials ─────────
    page_content = None
    total_pages = 1
    try:
        current_page = int(request.GET.get('page', 1))
    except (TypeError, ValueError):
        current_page = 1

    if material.material_type == 'text' and material.content:
        page_content, total_pages, current_page = _split_html_pages(material.content, current_page)

    # ── Precompute embed URL for video materials (handles common YouTube/Vimeo forms)
    embed_url = _video_embed_url(material.url) if material.material_type == 'video' else None

    return render(request, 'students/material_detail.html', {
        'course': course,
        'material': material,
        'progress': progress,
        'prev_material_id': prev_material_id,
        'next_material_id': next_material_id,
        'total_in_course': len(all_material_ids),
        'current_position': current_index + 1,
        'page_content': page_content,
        'total_pages': total_pages,
        'current_page': current_page,
        'embed_url': embed_url,
        'enrollment': enrollment,
    })


@student_required
@xframe_options_sameorigin
def pdf_reader(request, course_id, material_id):
    """Stream a published PDF for an enrolled student inside the same-site reader."""
    course = get_object_or_404(Course, pk=course_id, is_active=True)
    get_object_or_404(Enrollment, student=request.user, course=course, status__in=['active', 'completed'])
    material = get_object_or_404(
        CourseMaterial,
        pk=material_id,
        course=course,
        material_type='pdf',
        is_published=True,
    )
    if not material.file:
        raise Http404('PDF file not found.')

    try:
        material.file.open('rb')
    except (FileNotFoundError, OSError):
        raise Http404('PDF file not found.')

    return FileResponse(
        material.file,
        content_type='application/pdf',
        filename=material.file.name.rsplit('/', 1)[-1],
    )


# ── Class Sessions ────────────────────────────────────────────────
@student_required
def student_sessions(request):
    """Show scheduled sessions for all enrolled courses."""
    enrolled_course_ids = Enrollment.objects.filter(
        student=request.user, status__in=['active', 'completed']
    ).values_list('course_id', flat=True)

    sessions = ClassSession.objects.filter(
        course_id__in=enrolled_course_ids
    ).select_related('course').order_by('session_date', 'start_time')

    return render(request, 'students/class_sessions.html', {'sessions': sessions})


# ── Assignments & Submissions ─────────────────────────────────────
@student_required
def student_submissions(request):
    """List all assignments for enrolled courses and submission status."""
    enrolled_course_ids = Enrollment.objects.filter(
        student=request.user, status__in=['active', 'completed']
    ).values_list('course_id', flat=True)

    assignments = Assignment.objects.filter(
        course_id__in=enrolled_course_ids,
        is_published=True,
    ).select_related('course').order_by('due_date')

    my_submissions = {
        sub.assignment_id: sub
        for sub in Submission.objects.filter(student=request.user).select_related('grade')
    }

    for assignment in assignments:
        assignment.my_submission = my_submissions.get(assignment.pk)

    return render(request, 'students/student_submissions.html', {
        'assignments': assignments,
    })


@student_required
def submit_assignment(request, assignment_id):
    """Submit or resubmit work for an assignment."""
    enrolled_course_ids = Enrollment.objects.filter(
        student=request.user, status__in=['active', 'completed']
    ).values_list('course_id', flat=True)

    assignment = get_object_or_404(
        Assignment,
        pk=assignment_id,
        course_id__in=enrolled_course_ids,
        is_published=True,
    )

    existing = Submission.objects.filter(assignment=assignment, student=request.user).first()

    if request.method == 'POST':
        if assignment.is_past_due and not assignment.allow_late_submission:
            messages.error(request, 'The deadline for this assignment has passed and late submissions are not allowed.')
            return redirect('students:student_submissions')

        form = SubmissionForm(request.POST, request.FILES, instance=existing)
        if form.is_valid():
            old_file = None
            if existing and existing.file and 'file' in form.changed_data:
                # Defer deletion until after successful save
                old_file = existing.file

            sub = form.save(commit=False)
            sub.assignment = assignment
            sub.student = request.user
            sub.status = 'submitted'
            sub.save()
            
            # Delete old file only after successful DB commit
            if old_file:
                old_file.delete(save=False)
            
            messages.success(request, f'Your submission for "{assignment.title}" was received!')
            return redirect('students:submissions')
    else:
        form = SubmissionForm(instance=existing)

    return render(request, 'students/submit_assignment.html', {
        'assignment': assignment,
        'form': form,
        'existing': existing,
    })


# ── Student Profile ───────────────────────────────────────────────
class StudentProfileForm(django_forms.ModelForm):
    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'phone_number', 'nationality', 'gender', 'bio', 'profile_picture']
        widgets = {
            'first_name': django_forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': django_forms.TextInput(attrs={'class': 'form-control'}),
            'phone_number': django_forms.TextInput(attrs={'class': 'form-control', 'placeholder': '+254 700 000000'}),
            'nationality': django_forms.TextInput(attrs={'class': 'form-control'}),
            'gender': django_forms.Select(attrs={'class': 'form-select'}),
            'bio': django_forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Tell us a bit about yourself…'}),
            'profile_picture': django_forms.ClearableFileInput(attrs={'class': 'form-control'}),
        }


@student_required
def student_profile(request):
    """View and edit student profile."""
    if request.method == 'POST':
        form = StudentProfileForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Profile updated successfully!')
            return redirect('students:student_profile')
    else:
        form = StudentProfileForm(instance=request.user)

    enrollments = Enrollment.objects.filter(
        student=request.user, status__in=['active', 'completed']
    ).select_related('course')

    return render(request, 'students/student_profile.html', {
        'form': form,
        'enrollments': enrollments,
    })


# ── Course Enroll (public application redirect) ───────────────────
@student_required
def course_enroll(request):
    """Redirect student to the public courses page to apply."""
    return redirect('courses')
