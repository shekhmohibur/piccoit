from django.conf import settings
from django.db import models


class Inquiry(models.Model):
    class ServiceType(models.TextChoices):
        AUTOMATION = 'automation', 'Business Process Automation'
        CUSTOM_DEV = 'custom_dev', 'Custom Software & Web Apps'
        IT_INFRA = 'it_infra', 'IT Infrastructure & Cloud'
        INTEGRATION = 'integration', 'API & System Integration'
        CONSULTING = 'consulting', 'IT Strategy & Consulting'

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='inquiries',
    )
    full_name = models.CharField(max_length=120)
    email = models.EmailField()
    company = models.CharField(max_length=120, blank=True)
    service = models.CharField(
        max_length=30,
        choices=ServiceType.choices,
        default=ServiceType.AUTOMATION,
    )
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = 'Inquiries'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.full_name} ({self.company or 'Individual'}) - {self.get_service_display()}"