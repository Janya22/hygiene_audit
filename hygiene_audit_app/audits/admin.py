from django.contrib import admin

from .models import ChecklistItem, Audit, AuditResponse, Photo
admin.site.register(Audit)
admin.site.register(AuditResponse)
admin.site.register(Photo)
# Register your models here.

from .models import ChecklistItem


@admin.register(ChecklistItem)
class ChecklistItemAdmin(admin.ModelAdmin):

    list_display = (
        "category",
        "subcategory",
        "description",
        "severity",
    )

    list_filter = (
        "category",
        "severity",
    )

    search_fields = (
        "description",
        "category",
        "subcategory",
    )