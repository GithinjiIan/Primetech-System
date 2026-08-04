"""
Website forms — course application form for prospective students.
"""
from django import forms
from .models import CourseApplication, PartnershipApplication, contact


class NewsletterSignupForm(forms.Form):
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter your email',
            'required': True,
        })
    )


class NewsletterSendForm(forms.Form):
    TARGET_CHOICES = [
        ('subscribers', 'Newsletter Subscribers'),
        ('enrolled', 'Enrolled Students'),
        ('all_users', 'All Active Users'),
        ('subscribers_and_enrolled', 'Subscribers and Enrolled Students'),
    ]

    subject = forms.CharField(
        max_length=255,
        widget=forms.TextInput(attrs={'class': 'vTextField', 'style': 'width: 60%;'}),
    )
    body = forms.CharField(
        widget=forms.Textarea(attrs={'class': 'vLargeTextField', 'rows': 10}),
    )
    target = forms.ChoiceField(choices=TARGET_CHOICES)
    create_notifications = forms.BooleanField(
        required=False,
        initial=True,
        label='Create in-app notifications for users',
    )


class CourseApplicationForm(forms.ModelForm):
    """Form for prospective students to apply for a course."""

    # Not a model field with a stored value of its own — it just gates
    # submission and gets written straight into agreed_to_terms below.
    agreed_to_terms = forms.BooleanField(
        required=True,
        label='I agree to the terms',
        error_messages={
            'required': 'Please confirm you consent to PrimeTech Foundation '
                        'processing your data before submitting.',
        },
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input mt-1'}),
    )

    class Meta:
        model = CourseApplication
        # NOTE: 'course' is intentionally excluded. It's set explicitly in
        # apply_for_course() from the URL's course_id, which is the single
        # source of truth. Accepting it from POST as well was redundant and
        # meant a tampered/missing hidden field could fail form validation
        # for a course that was never actually being applied to.
        fields = ['full_name', 'email', 'phone_number', 'education_level', 'nationality', 'gender', 'employment_status', 'motivation', 'agreed_to_terms']
        widgets = {
            'full_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Full name',
            }),
            'email': forms.EmailInput(attrs={
                'class': 'form-control',
                'placeholder': 'Email address',
            }),
            'phone_number': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Phone number',
            }),
            'education_level': forms.Select(attrs={
                'class': 'form-select',
            }),
            'nationality': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nationality',
            }),
            'gender': forms.Select(attrs={
                'class': 'form-select',
            }),
            'employment_status': forms.Select(attrs={
                'class': 'form-select',
            }),
            'motivation': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Why are you interested in this course?',
            }),
        }


class PartnershipApplicationForm(forms.ModelForm):
    """Form for prospective partners to enquire about collaboration."""

    class Meta:
        model = PartnershipApplication
        fields = ['full_name', 'email', 'phone_number', 'organization_name', 'partnership_type', 'interested_in', 'about_proposal']
        widgets = {
            'full_name': forms.TextInput(attrs={
                'class': 'form-control form-control-lg',
                'placeholder': 'e.g. Jane Muthoni',
            }),
            'email': forms.EmailInput(attrs={
                'class': 'form-control form-control-lg',
                'placeholder': 'jane@company.com',
            }),
            'phone_number': forms.TextInput(attrs={
                'class': 'form-control form-control-lg',
                'placeholder': '+254 712 345 678',
            }),
            'organization_name': forms.TextInput(attrs={
                'class': 'form-control form-control-lg',
                'placeholder': 'e.g. TechCorp Ltd',
            }),
            'partnership_type': forms.Select(attrs={
                'class': 'form-select form-select-lg',
            }),
            'interested_in': forms.Select(attrs={
                'class': 'form-select form-select-lg',
            }),
            'about_proposal': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Tell us about your idea for collaboration...',
            }),
        }


class contactform(forms.ModelForm):
    class Meta:
        model = contact
        fields = ['name', 'email', 'message']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control form-control-lg',
                'placeholder': 'e.g. Jane Muthoni',
            }),
            'email': forms.EmailInput(attrs={
                'class': 'form-control form-control-lg',
                'placeholder': 'jane@company.com',
            }),

            'message': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Tell us about your message...',
            }),
        }