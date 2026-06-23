from django.urls import path

from . import views

urlpatterns = [
    path('reports/', views.audit_list, name='audit_list'),
    path('chakka/', views.view_chakka, name='view_chakka'),
]
