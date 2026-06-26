from openpyxl import load_workbook

from django.core.management.base import BaseCommand
from django.conf import settings

import os

from audits.models import ChecklistItem, Severity


class Command(BaseCommand):

    def handle(self, *args, **kwargs):

        file_path = os.path.join(
            settings.BASE_DIR,
            "imports",
            "checklist.xlsx"
        )

        wb = load_workbook(file_path)
        ws = wb.active

        current_category = None
        current_subcategory = ""

        count = 0

        for row in ws.iter_rows(values_only=True):

            if not any(row):
                continue

            s_no = row[0]
            description = row[1]
            criteria = row[2]

            # CATEGORY
            # Example:
            # ('RECEIVING', None, None)
            if (
                isinstance(s_no, str)
                and description is None
                and criteria is None
            ):
                current_category = s_no.strip()
                current_subcategory = ""
                continue

            # SUBCATEGORY
            # Example:
            # (None, 'Dry Store', None)
            if (
                s_no is None
                and description
                and criteria is None
            ):
                current_subcategory = str(description).strip()
                continue

            # CHECKLIST ITEM
            # Example:
            # (11, 'Dry store area...', 'Minor')
            if (
                isinstance(s_no, int)
                and description
                and criteria
            ):

                severity = (
                    Severity.MAJOR
                    if str(criteria).strip().lower() == "major"
                    else Severity.MINOR
                )

                ChecklistItem.objects.create(
                    category=current_category,
                    subcategory=current_subcategory,
                    description=str(description).strip(),
                    severity=severity,
                )

                count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Imported {count} checklist items"
            )
        )