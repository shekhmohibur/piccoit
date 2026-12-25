from django.conf import settings
from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver


class UserProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='profile',
    )
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True)
    company = models.CharField(max_length=150, blank=True)
    job_title = models.CharField(max_length=120, blank=True)
    phone = models.CharField(max_length=30, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Profile: {self.user.username}"


class ClientRecord(models.Model):
    class DeliverableType(models.TextChoices):
        WEB = 'web', 'Website / Web App'
        APP = 'app', 'Mobile App'
        AUTOMATION = 'automation', 'Business Automation'
        IT_SERVICE = 'it_service', 'IT Solutions & Cloud'
        CUSTOM_SOFTWARE = 'custom_software', 'Custom Software'
        MAINTENANCE = 'maintenance', 'Maintenance & Support'

    class BillingType(models.TextChoices):
        MONTHLY = 'monthly', 'Monthly'
        ONE_TIME = 'one_time', 'One-Time Bill'
        HYBRID = 'hybrid', 'One-Time + Monthly'

    class PaymentStatus(models.TextChoices):
        PAID = 'paid', 'Paid'
        PENDING = 'pending', 'Pending'
        PARTIAL = 'partial', 'Partial'
        OVERDUE = 'overdue', 'Overdue'

    client_name = models.CharField(max_length=150)
    phone = models.CharField(max_length=30, blank=True)
    email = models.EmailField(blank=True)
    address = models.TextField(blank=True)
    deliverable_type = models.CharField(
        max_length=30,
        choices=DeliverableType.choices,
        default=DeliverableType.WEB,
    )
    service_name = models.CharField(max_length=180)
    billing_type = models.CharField(
        max_length=20,
        choices=BillingType.choices,
        default=BillingType.MONTHLY,
    )
    monthly_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    one_time_bill = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    payment_status = models.CharField(
        max_length=20,
        choices=PaymentStatus.choices,
        default=PaymentStatus.PENDING,
    )
    duration = models.CharField(max_length=100, blank=True)
    start_date = models.DateField(null=True, blank=True)
    next_due_date = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.client_name} - {self.service_name}"


class ServiceOrder(models.Model):
    class OrderStatus(models.TextChoices):
        PENDING = 'pending', 'Pending Review'
        APPROVED = 'approved', 'Approved'
        IN_PROGRESS = 'in_progress', 'In Progress'
        COMPLETED = 'completed', 'Completed'
        CANCELLED = 'cancelled', 'Cancelled'

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='orders',
    )
    service = models.ForeignKey(
        'services.Service',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='orders',
    )
    client_name = models.CharField(max_length=150)
    phone = models.CharField(max_length=30, blank=True)
    email = models.EmailField()
    address = models.TextField(blank=True)
    deliverable_type = models.CharField(
        max_length=30,
        choices=ClientRecord.DeliverableType.choices,
        default=ClientRecord.DeliverableType.WEB,
    )
    project_title = models.CharField(max_length=180)
    billing_preference = models.CharField(
        max_length=20,
        choices=ClientRecord.BillingType.choices,
        default=ClientRecord.BillingType.ONE_TIME,
    )
    budget = models.CharField(max_length=80, blank=True)
    timeline = models.CharField(max_length=100, blank=True)
    requirements = models.TextField()
    status = models.CharField(
        max_length=20,
        choices=OrderStatus.choices,
        default=OrderStatus.PENDING,
    )
    client_record = models.OneToOneField(
        ClientRecord,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='source_order',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Order #{self.pk} - {self.client_name} ({self.project_title})"


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def create_or_update_user_profile(sender, instance, created, **kwargs):
    if created:
        UserProfile.objects.get_or_create(user=instance)