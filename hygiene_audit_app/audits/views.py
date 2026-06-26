from django.shortcuts import (render, redirect)
from django.http import HttpResponse

from .models import (Audit, ChecklistItem, AuditResponse)

# Create your views here.

# write a simple view to display a list of audits
def audit_list(request):
    audits = Audit.objects.all()
    return render(request, "audits/audit_list.html", {"audits": audits})


def create_audit(request):

    if request.method == "POST":

        audit = Audit.objects.create(
            location=request.POST.get("location"),
            audit_date=request.POST.get("audit_date"),
        )

        checklist_items = ChecklistItem.objects.all()

        for item in checklist_items:

            AuditResponse.objects.create(
                audit=audit,
                checklist_item=item
            )

        return redirect(
            "audit_form",
            audit_id=audit.id
        )

    return render(
        request,
        "audits/create_audit.html"
    )

def audit_form(request, audit_id):

    audit = Audit.objects.get(
        id=audit_id
    )

    if request.method == "POST":

        responses = AuditResponse.objects.filter(
            audit=audit
        )

        for response in responses:

            selected = request.POST.get(
                f"response_{response.id}"
            )

            if selected:

                response.response = selected
                response.save()

    responses = AuditResponse.objects.filter(
        audit=audit
    ).select_related(
        "checklist_item"
    )

    context = {
        "audit": audit,
        "responses": responses,
    }

    return render(
        request,
        "audits/audit_form.html",
        context
    )