from django.urls import path

from core import health

from . import views

app_name = "solver"
urlpatterns = [
    path("", views.index, name="index"),
    path("api/solve/", views.api_solve, name="api_solve"),
    path("api/solve/async/", views.api_solve_async, name="api_solve_async"),
    path("api/solve/status/<str:task_id>/", views.api_solve_status, name="api_solve_status"),
    path("healthz", views.healthz, name="healthz"),
    path("healthz/full", health.full, name="healthz_full"),
]
