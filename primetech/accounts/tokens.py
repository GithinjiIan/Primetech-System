"""Custom token generator for email verification."""
from django.contrib.auth.tokens import PasswordResetTokenGenerator as DjangoPasswordResetTokenGenerator


class EmailVerificationTokenGenerator(DjangoPasswordResetTokenGenerator):
    """Token generator for email verification links."""

    def _make_hash_value(self, user, timestamp):
        return str(user.pk) + str(timestamp) + str(user.email_verified)


email_verification_token = EmailVerificationTokenGenerator()
