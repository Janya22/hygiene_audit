from django.shortcuts import render
from django.http import HttpResponse

from .models import Audit

# Create your views here.

# write a simple view to display a list of audits
def audit_list(request):
    audits = Audit.objects.all()
    return render(request, "audits/audit_list.html", {"audits": audits})


def view_chakka(request):
    return HttpResponse("hello chakka")