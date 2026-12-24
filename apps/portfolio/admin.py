from django.contrib import admin
from .models import Project


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ('title', 'client', 'category', 'completed_date', 'is_featured', 'order')
    list_editable = ('is_featured', 'order')
    list_filter = ('is_featured', 'category', 'completed_date')
    search_fields = ('title', 'client', 'category', 'description')
    prepopulated_fields = {'slug': ('title',)}
    ordering = ('order', '-completed_date', 'title')