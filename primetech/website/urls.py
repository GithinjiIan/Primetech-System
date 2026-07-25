from django.urls import path
from django.views.generic import TemplateView
from . import views

#app_name = 'website'

urlpatterns = [
    path('', views.home_view, name='home'),
    path('about/', views.about, name='about'),
    path('contact/', views.contact, name='contact'),
    path('partnership/', views.partnership, name='partnership'),
    path('courses/', views.courses, name='courses'),
    path('courses/<int:course_id>/apply/', views.apply_for_course, name='apply_for_course'),
    path('newsletter-signup/', views.newsletter_signup, name='newsletter_signup'),
    path('privacy-policy/', TemplateView.as_view(template_name='website/privacy_policy.html'), name='privacy_policy'),
    path('terms-of-use/', TemplateView.as_view(template_name='website/terms_of_use.html'), name='terms_of_use'),
    path('accessibility/', TemplateView.as_view(template_name='website/accessibility.html'), name='accessibility'),
]
