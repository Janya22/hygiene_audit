from openpyxl import load_workbook
import os

file_path = os.path.join(os.path.dirname(__file__), '..', 'imports', 'checklist.xlsx')
file_path = os.path.abspath(file_path)
print('Opening:', file_path)
wb = load_workbook(file_path)
ws = wb.active

for i, row in enumerate(ws.iter_rows(values_only=True), start=1):
    print(i, row)
    if i >= 40:
        break
