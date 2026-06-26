from django.urls import path
from . import views

urlpatterns = [
    path('reports/', views.audit_list, name='audit_list'),
    path('new-audit/', views.create_audit, name='create_audit'),
    path('audit/<int:audit_id>/', views.audit_form, name='audit_form'),
]
