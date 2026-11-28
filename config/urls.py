from django.contrib import admin
from django.urls import include, path

# tên "login"/"logout" được dùng trực tiếp bởi LOGIN_URL

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/", include("api.urls")),
    path("tai-khoan/", include("accounts.urls")),
    path("truc-quan/", include("visualization.urls")),
    path("lop-hoc/", include("classroom.urls")),
    path("", include("solver.urls")),
]
