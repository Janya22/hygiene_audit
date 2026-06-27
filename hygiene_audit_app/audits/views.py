from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.db.models import Q

from .models import Audit, ChecklistItem, AuditResponse, Photo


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

        return redirect("audit_form", audit_id=audit.id)

    return render(request, "audits/create_audit.html")


def audit_form(request, audit_id):

    audit = get_object_or_404(Audit, id=audit_id)

    # --------------------------
    # SAVE POST RESPONSES
    # --------------------------
    if request.method == "POST":

        responses = AuditResponse.objects.filter(audit=audit)

        for response in responses:
            selected = request.POST.get(f"response_{response.id}")

            if selected:
                response.response = selected
                response.save()

        return redirect("audit_form", audit_id=audit.id)

    # --------------------------
    # BASE QUERYSET
    # --------------------------
    responses = (
        AuditResponse.objects
        .filter(audit=audit)
        .select_related("checklist_item")
        .prefetch_related("photos")
    )

    # --------------------------
    # FILTERS
    # --------------------------
    search = request.GET.get("search", "")
    selected_categories = request.GET.getlist("category")

    if search:
        responses = responses.filter(
            Q(checklist_item__description__icontains=search) |
            Q(checklist_item__category__icontains=search)
        )

    if selected_categories:
        responses = responses.filter(
            checklist_item__category__in=selected_categories
        )

    # --------------------------
    # DISTINCT CATEGORIES FOR UI
    # --------------------------
    categories = (
        ChecklistItem.objects
        .values_list("category", flat=True)
        .distinct()
        .order_by("category")
    )

    # --------------------------
    # CONTEXT (FIXED — YOU HAD DUPLICATE RETURN ISSUE)
    # --------------------------
    context = {
        "audit": audit,
        "responses": responses,
        "categories": categories,
        "selected_categories": selected_categories,
        "search": search,
    }

    return render(request, "audits/audit_form.html", context)


# --------------------------
# AJAX UPLOAD PHOTO
# --------------------------
def upload_photo(request, audit_id, response_id):

    if request.method == "POST":

        response = get_object_or_404(AuditResponse, id=response_id)

        if "image" not in request.FILES:
            return JsonResponse({"success": False, "error": "No image received"}, status=400)

        image = request.FILES["image"]

        photo = Photo.objects.create(
            audit_response=response,
            image=image
        )

        return JsonResponse({
            "success": True,
            "photo_id": photo.id,
            "image_url": photo.image.url
        })

    return JsonResponse({"success": False}, status=400)


# --------------------------
# DELETE PHOTO
# --------------------------
def delete_photo(request, photo_id):

    if request.method == "POST":

        photo = get_object_or_404(Photo, id=photo_id)
        photo.delete()

        return JsonResponse({"success": True})

    return JsonResponse({"success": False}, status=400)