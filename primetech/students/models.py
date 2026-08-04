
# Create your models here.
import uuid
from django.db import models


class Certificate(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    enrollment = models.OneToOneField(
        'website.Enrollment',
        on_delete=models.CASCADE,
        related_name='certificate',
    )
    issued_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-issued_at']

    def __str__(self):
        return f"Certificate: {self.enrollment.student} — {self.enrollment.course}"