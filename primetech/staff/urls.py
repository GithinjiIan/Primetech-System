from django.urls import path
from . import views

app_name = 'staff'

urlpatterns = [
    path('dashboard/', views.staff_dashboard, name='dashboard'),
    path('profile/', views.instructor_profile, name='profile'),
    path('course_allocation/', views.course_allocation, name='course_allocation'),
    path('students_rollcall/', views.students_rollcall, name='students_rollcall'),
    path('courses_setup/', views.courses_setup, name='courses_setup'),
    path('courses_setup/reorder/', views.reorder_content, name='reorder_content'),
    path('course-materials/<int:material_id>/pdf/', views.pdf_preview, name='pdf_preview'),
    path('class_sessions/', views.class_sessions, name='sessions'),
    path('assignments/', views.manage_assignments, name='assignments'),
    path('submissions/', views.student_submissions, name='submissions'),
    path('submissions/<int:submission_id>/grade/', views.grade_submission, name='grade_submission'),
    path('notifications/send/', views.send_notification, name='send_notification'),
]
