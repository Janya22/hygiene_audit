from django.urls import path
from . import views

urlpatterns = [

    # List all audits
    path(
        "",
        views.audit_list,
        name="audit_list"
    ),

    # Create new audit
    path(
        "create/",
        views.create_audit,
        name="create_audit"
    ),

    # Audit form (main UI)
    path(
        "audit/<int:audit_id>/",
        views.audit_form,
        name="audit_form"
    ),

    # Upload photo (AJAX)
    path(
        "audit/<int:audit_id>/response/<int:response_id>/upload-photo/",
        views.upload_photo,
        name="upload_photo"
    ),

    # Delete photo (AJAX)
    path(
        "photo/<int:photo_id>/delete/",
        views.delete_photo,
        name="delete_photo"
    ),

    # Export audit to Excel
    path(
        "audit/<int:audit_id>/export/",
        views.generate_excel,
        name="generate_excel"
    ),

]