"""
URL configuration for the accounts app.
"""
from django.contrib.auth import views as auth_views
from django.urls import path, reverse_lazy

from .forms import AsyncPasswordResetForm, ForcePasswordChangeForm
from . import views

app_name = 'accounts'

urlpatterns = [
    # Authentication
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),

    # Password management
    path('password/change/', views.force_password_change, name='force_password_change'),
    path(
        'password/forgot/',
        auth_views.PasswordResetView.as_view(
            form_class=AsyncPasswordResetForm,
            template_name='accounts/forgotpassword.html',
            success_url=reverse_lazy('accounts:password_reset_done'),
        ),
        name='forgot_password',
    ),
    path(
        'password/forgot/done/',
        auth_views.PasswordResetDoneView.as_view(
            template_name='accounts/password_reset_done.html',
        ),
        name='password_reset_done',
    ),
    path(
        'password/reset/<uidb64>/<token>/',
        auth_views.PasswordResetConfirmView.as_view(
            form_class=ForcePasswordChangeForm,
            template_name='accounts/password_reset_confirm.html',
            success_url=reverse_lazy('accounts:password_reset_complete'),
        ),
        name='password_reset_confirm',
    ),
    path(
        'password/reset/complete/',
        auth_views.PasswordResetCompleteView.as_view(
            template_name='accounts/password_reset_complete.html',
        ),
        name='password_reset_complete',
    ),

    # Email verification
    path('verify-email/<uidb64>/<token>/', views.verify_email, name='verify_email'),

]
