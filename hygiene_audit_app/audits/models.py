from django.db import models
class Location(models.TextChoices):
    LOADING_BAY = "LOADING_BAY", "Loading Bay / Garbage Room"
    MAIN_KITCHEN = "MAIN_KITCHEN", "Main Kitchen"
    OUI_BAR = "OUI_BAR", "Oui Bar"
    KRUSH_KITCHEN = "KRUSH_KITCHEN", "Krush Kitchen"
    JONES_KITCHEN = "JONES_KITCHEN", "Jones The Grocer Kitchen"
    JONES_BAR = "JONES_BAR", "Jones The Grocer Bar"
    RED_ROOF = "RED_ROOF", "Red Roof"

class Severity(models.TextChoices):
    MAJOR = "MAJOR", "Major"
    MINOR = "MINOR", "Minor"

class ResponseStatus(models.TextChoices):
    COMPLIANT = "COMPLIANT", "Compliant"
    NON_COMPLIANT = "NON_COMPLIANT", "Non-Compliant"
    NA = "NA", "N/A"

class ChecklistItem(models.Model):

    category = models.CharField(max_length=100)

    subcategory = models.CharField(
        max_length=100,
        blank=True
    )

    description = models.TextField()

    severity = models.CharField(
        max_length=10,
        choices=Severity.choices
    )

    def __str__(self):
        return self.description
    
class Audit(models.Model):

    location = models.CharField(
        max_length=50,
        choices=Location.choices
    )

    audit_date = models.DateField()

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return (
            f"{self.get_location_display()} "
            f"- {self.audit_date}"
        )
    
class AuditResponse(models.Model):

    audit = models.ForeignKey(
        Audit,
        on_delete=models.CASCADE
    )

    checklist_item = models.ForeignKey(
        ChecklistItem,
        on_delete=models.CASCADE,
    )

    response = models.CharField(
        max_length=20,
        choices=ResponseStatus.choices,
         blank=True
    )

    remarks = models.TextField(
        blank=True,
        default=""
    )

    # To make sure that each checklist item can only have one response per audit, we can add a unique constraint on the combination of audit and checklist_item fields in the AuditResponse model.
    class Meta:
        unique_together = (
            "audit",
            "checklist_item"
        )

    def __str__(self):
        return (
            f"{self.audit} - "
            f"{self.checklist_item}"
        )
    
class Photo(models.Model):

    audit_response = models.ForeignKey(
        AuditResponse,
        on_delete=models.CASCADE,
        related_name="photos"
    )

    image = models.ImageField(
        upload_to="audit_photos/"
    )

    uploaded_at = models.DateTimeField(
        auto_now_add=True
    )




# Create your models here.
