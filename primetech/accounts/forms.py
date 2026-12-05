"""
Forms for authentication and user management.
"""
from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, PasswordResetForm, SetPasswordForm

User = get_user_model()


class LoginForm(AuthenticationForm):
    """Custom login form using email."""

    username = forms.EmailField(
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'Email address',
            'id': 'loginEmail',
        })
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Password',
            'id': 'loginPassword',
        })
    )
    remember_me = forms.BooleanField(
        required=False,
        widget=forms.CheckboxInput(attrs={
            'class': 'form-check-input',
            'id': 'rememberMe',
        })
    )


class ForcePasswordChangeForm(SetPasswordForm):
    """Form shown when user must change their temporary password."""

    new_password1 = forms.CharField(
        label='New Password',
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'New password',
            'id': 'newPassword',
        })
    )
    new_password2 = forms.CharField(
        label='Confirm Password',
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Confirm new password',
            'id': 'confirmPassword',
        })
    )


class AsyncPasswordResetForm(PasswordResetForm):
    """Use Django's reset form eligibility rules while queueing email delivery."""

    email = forms.EmailField(
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter your email',
            'id': 'email',
        })
    )

    def save(self, *args, **kwargs):
        from notifications.tasks import send_password_reset_email

        for user in self.get_users(self.cleaned_data['email']):
            send_password_reset_email.delay(user.pk)
