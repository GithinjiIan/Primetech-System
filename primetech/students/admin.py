from django.contrib import admin
from .models import Certificate
# Register your models here.

@admin.register(Certificate)
class CertificateAdmin(admin.ModelAdmin):
    list_display = ('id', 'enrollment', 'issued_at')
    search_fields = ('id', 'enrollment__student__email', 'enrollment__course__title')
    list_filter = ('issued_at',)
    ordering = ('-issued_at',)