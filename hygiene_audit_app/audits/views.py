from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse, HttpResponse
from django.db.models import Q
from django.conf import settings
import os
from io import BytesIO
import openpyxl
from openpyxl.utils import get_column_letter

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

    # Ensure every audit has a response record for each checklist item,
    # even if the user has not selected an answer yet.
    existing_item_ids = AuditResponse.objects.filter(audit=audit).values_list('checklist_item_id', flat=True)
    missing_items = ChecklistItem.objects.exclude(id__in=existing_item_ids)
    if missing_items.exists():
        AuditResponse.objects.bulk_create(
            AuditResponse(audit=audit, checklist_item=item)
            for item in missing_items
        )

    # --------------------------
    # SAVE POST RESPONSES
    # --------------------------
    if request.method == "POST":

        responses = AuditResponse.objects.filter(audit=audit)

        for response in responses:
            selected = request.POST.get(f"response_{response.id}")
            remarks = request.POST.get(f"remarks_{response.id}")

            if selected:
                response.response = selected

            if remarks is not None:
                response.remarks = remarks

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

# GENERATE EXCEL FROM TEMPLATE

def generate_excel(request, audit_id):

    audit = get_object_or_404(Audit, id=audit_id)

    # Responses ordered by checklist item id for stable rows
    responses = (
        AuditResponse.objects
        .filter(audit=audit)
        .select_related('checklist_item')
        .order_by('checklist_item__id')
    )

    # Try to open template
    template_path = os.path.join(settings.BASE_DIR, 'imports', 'checklist.xlsx')

    if os.path.exists(template_path):
        wb = openpyxl.load_workbook(template_path)
        ws = wb.active

        # try to find header row that contains 'Result' and 'Score'
        header_row = None
        result_col = None
        score_col = None

        for r in range(1, 21):
            for c in range(1, 20):
                val = ws.cell(row=r, column=c).value
                if val and isinstance(val, str) and 'result' in val.lower():
                    header_row = r
                    result_col = c
                if val and isinstance(val, str) and 'score' in val.lower():
                    header_row = r if header_row is None else header_row
                    score_col = c
            if header_row:
                break

        # if we couldn't detect, default to Result=D (4), Score=E (5) with header at row 12
        if header_row is None:
            header_row = 12
            result_col = 4
            score_col = 5
            ws.cell(row=header_row, column=1).value = 'Item No'
            ws.cell(row=header_row, column=2).value = 'Category'
            ws.cell(row=header_row, column=3).value = 'Subcategory'
            ws.cell(row=header_row, column=4).value = 'Result'
            ws.cell(row=header_row, column=5).value = 'Score'

        start_row = header_row + 1

    else:
        # create a simple workbook
        wb = openpyxl.Workbook()
        ws = wb.active
        header_row = 12
        start_row = 13
        ws.cell(row=header_row, column=1).value = 'Item No'
        ws.cell(row=header_row, column=2).value = 'Category'
        ws.cell(row=header_row, column=3).value = 'Subcategory'
        ws.cell(row=header_row, column=4).value = 'Description'
        ws.cell(row=header_row, column=5).value = 'Result'
        ws.cell(row=header_row, column=6).value = 'Score'
        # adjust result/score columns when template missing
        result_col = 5
        score_col = 6

    # If the template had Result in a different column but Score expected in column with 'score' keyword,
    # prefer to keep score in the column we detected. For consistency with the sheet formula described by user
    # we will write scores into the detected score_col; if no score_col detected above then use column 5.
    if score_col is None:
        score_col = 5
    if result_col is None:
        result_col = score_col - 1

    # Fill location if possible (search for a cell labeled 'Location' or set A2)
    found_loc = False
    for r in range(1, 10):
        for c in range(1, 6):
            val = ws.cell(row=r, column=c).value
            if val and isinstance(val, str) and 'location' in val.lower():
                ws.cell(row=r, column=c+1).value = audit.get_location_display()
                found_loc = True
                break
        if found_loc:
            break
    if not found_loc:
        ws.cell(row=2, column=1).value = 'Location:'
        ws.cell(row=2, column=2).value = audit.get_location_display()

    # Determine the rows in the worksheet that correspond to checklist items.
    item_rows = []
    if os.path.exists(template_path):
        for r in range(start_row, ws.max_row + 1):
            val = ws.cell(row=r, column=1).value
            if isinstance(val, int):
                item_rows.append(r)
    else:
        # If template doesn't exist, we write sequentially starting from start_row
        item_rows = [start_row + idx for idx in range(len(responses))]

    # Helper to get writable cell coordinates (top-left of merged range if applicable)
    def writable_cell(r, c):
        for mr in ws.merged_cells.ranges:
            try:
                if mr.min_row <= r <= mr.max_row and mr.min_col <= c <= mr.max_col:
                    return mr.min_row, mr.min_col
            except Exception:
                continue
        return r, c

    # Write responses into the worksheet.
    for idx, resp in enumerate(responses):
        if idx >= len(item_rows):
            break
        row = item_rows[idx]

        # Map response value to Excel display value
        if resp.response == 'COMPLIANT':
            result_text = 'Compliant'
            score_deduction = 0.0
        elif resp.response == 'NA':
            result_text = 'N/A'
            score_deduction = 0.0
        elif resp.response == 'NON_COMPLIANT':
            # Use 'Major' or 'Minor' as expected by the template formula
            result_text = resp.checklist_item.get_severity_display()
            if resp.checklist_item.severity == 'MAJOR':
                score_deduction = -0.03
            elif resp.checklist_item.severity == 'MINOR':
                score_deduction = -0.01
            else:
                score_deduction = 0.0
        else:
            result_text = ''
            score_deduction = 0.0

        wr, wc = writable_cell(row, result_col)
        ws.cell(row=wr, column=wc).value = result_text

        wrs, wcs = writable_cell(row, score_col)
        ws.cell(row=wrs, column=wcs).value = score_deduction
        ws.cell(row=wrs, column=wcs).number_format = '0.00;-0.00;0'

    # Write the total score formula to the cell to the right of the cell containing "Total Score"
    total_score_row = None
    total_score_col = None
    for r in range(1, ws.max_row + 1):
        for c in range(1, ws.max_column + 1):
            val = ws.cell(row=r, column=c).value
            if val and isinstance(val, str) and 'total score' in val.lower():
                total_score_row = r
                total_score_col = c
                break
        if total_score_row:
            break

    score_col_letter = get_column_letter(score_col)
    min_r = min(item_rows) if item_rows else start_row
    max_r = max(item_rows) if item_rows else start_row

    if total_score_row and total_score_col:
        w_tsr, w_tsc = writable_cell(total_score_row, total_score_col + 1)
        ws.cell(row=w_tsr, column=w_tsc).value = f"=100%+SUM({score_col_letter}{min_r}:{score_col_letter}{max_r})"
        ws.cell(row=w_tsr, column=w_tsc).number_format = '0.00%'
    else:
        # If template doesn't exist, append Total Score row at the bottom
        total_score_row = max_r + 2
        ws.cell(row=total_score_row, column=result_col).value = 'Total Score'
        ws.cell(row=total_score_row, column=score_col).value = f"=100%+SUM({score_col_letter}{min_r}:{score_col_letter}{max_r})"
        ws.cell(row=total_score_row, column=score_col).number_format = '0.00%'

    # Prepare workbook in memory
    output = BytesIO()
    wb.save(output)
    output.seek(0)

    filename = f"audit_{audit.id}_checklist.xlsx"
    response = HttpResponse(
        output.getvalue(),
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response


# DELETE PHOTO

def delete_photo(request, photo_id):

    if request.method == "POST":

        photo = get_object_or_404(Photo, id=photo_id)
        photo.delete()

        return JsonResponse({"success": True})

    return JsonResponse({"success": False}, status=400)