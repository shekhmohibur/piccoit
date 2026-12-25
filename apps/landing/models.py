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


class SiteSettings(models.Model):
    # Brand & Identity
    site_name = models.CharField(max_length=100, default='Piccoit')
    tagline = models.CharField(
        max_length=200,
        default='Business Automation & Enterprise IT Solutions',
    )
    logo = models.ImageField(upload_to='site/', blank=True, null=True)
    favicon = models.ImageField(upload_to='site/', blank=True, null=True)

    # Homepage Hero & CTA
    hero_badge = models.CharField(
        max_length=150,
        default='Business Automation, Custom Software & Enterprise IT',
    )
    hero_title = models.CharField(
        max_length=220,
        default='Software and automation built for modern operations.',
    )
    hero_subtitle = models.TextField(
        default='Piccoit designs and ships custom web applications, mobile apps, and automated business workflows—backed by a transparent client portal from day one.',
    )
    cta_title = models.CharField(
        max_length=200,
        default='Ready to automate and scale your operations?',
    )
    cta_subtitle = models.TextField(
        default='Submit a direct project order through our client portal or schedule a technical consultation with our engineers.',
    )

    # Contact & Business Info
    contact_email = models.EmailField(blank=True)
    contact_phone = models.CharField(max_length=40, blank=True)
    office_address = models.TextField(blank=True)
    business_hours = models.CharField(max_length=120, blank=True)

    # Social Links
    linkedin_url = models.URLField(blank=True)
    github_url = models.URLField(blank=True)
    facebook_url = models.URLField(blank=True)
    twitter_url = models.URLField(blank=True)

    # SEO & Feature Toggles
    meta_description = models.CharField(
        max_length=300,
        blank=True,
        default='Piccoit builds custom business automation, web applications, mobile apps, and enterprise IT solutions.',
    )
    footer_copyright = models.CharField(max_length=150, blank=True)
    accepting_orders = models.BooleanField(default=True)
    accepting_consultations = models.BooleanField(default=True)
    show_portfolio_section = models.BooleanField(default=True)

    # Google AdSense
    adsense_enabled = models.BooleanField(default=False)
    adsense_client_id = models.CharField(
        max_length=40,
        blank=True,
        help_text='Format: ca-pub-XXXXXXXXXXXXXXXX',
    )
    ads_txt_content = models.TextField(
        blank=True,
        help_text='Example: google.com, pub-XXXXXXXXXXXXXXXX, DIRECT, f08c47fec0942fa0',
    )

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Site Settings'
        verbose_name_plural = 'Site Settings'

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def load(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    def __str__(self):
        return f"{self.site_name} Settings"