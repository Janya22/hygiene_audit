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
        count = 0

        for row in ws.iter_rows(values_only=True):

            s_no = row[0]
            description = row[1]
            criteria = row[2]

            # Skip completely empty rows
            if not any(row):
                continue

            # CATEGORY ROW
            #
            # Example:
            # None | RECEIVING | None
            #
            if (
                s_no is None
                and description
                and criteria is None
            ):
                current_category = str(description).strip()
                continue

            # CHECKLIST ITEM ROW
            #
            # Example:
            # 1 | No signs of re-freezing | Major
            #
            if (
                s_no is not None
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
                    subcategory="",
                    description=str(description).strip(),
                    severity=severity,
                )

                count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Imported {count} checklist items"
            )
        )