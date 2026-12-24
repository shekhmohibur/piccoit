from django.contrib import admin
from .models import Inquiry


@admin.register(Inquiry)
class InquiryAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'email', 'company', 'service', 'user', 'created_at')
    list_filter = ('service', 'created_at')
    search_fields = ('full_name', 'email', 'company', 'message', 'user__username')
    raw_id_fields = ('user',)