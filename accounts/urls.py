from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

urlpatterns = [
    path("login/", views.RoleLoginView.as_view(), name="login"),
    path("doi-mat-khau/", views.ChangePasswordView.as_view(), name="password_change"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("dashboard/sinh-vien/", views.student_dashboard, name="student_dashboard"),
    path("dashboard/giang-vien/", views.lecturer_dashboard, name="lecturer_dashboard"),
    path("dashboard/nghien-cuu/", views.research_dashboard, name="research_dashboard"),
    path("dashboard/quan-tri/", views.admin_dashboard, name="admin_dashboard"),
]
