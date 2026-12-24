from django.contrib import admin
from .models import ClientRecord, ServiceOrder, UserProfile


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'company', 'job_title', 'phone', 'updated_at')
    search_fields = ('user__username', 'user__email', 'company', 'job_title')
    raw_id_fields = ('user',)


@admin.register(ClientRecord)
class ClientRecordAdmin(admin.ModelAdmin):
    list_display = (
        'client_name',
        'deliverable_type',
        'service_name',
        'billing_type',
        'monthly_amount',
        'one_time_bill',
        'payment_status',
        'duration',
        'next_due_date',
    )
    list_filter = ('deliverable_type', 'billing_type', 'payment_status')
    search_fields = ('client_name', 'email', 'phone', 'address', 'service_name')


@admin.register(ServiceOrder)
class ServiceOrderAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'project_title',
        'user',
        'deliverable_type',
        'billing_preference',
        'status',
        'created_at',
    )
    list_filter = ('status', 'deliverable_type', 'billing_preference', 'created_at')
    search_fields = ('project_title', 'user__username', 'user__email', 'company', 'requirements')
    raw_id_fields = ('user', 'service', 'converted_client')