from django.urls import path

from . import views as v

app_name = "classroom"
urlpatterns = [
    path("", v.index, name="index"),
    path("tao/", v.create_class, name="create"),
    path("<int:pk>/", v.detail, name="detail"),
    path("<int:pk>/sinh-vien/them/", v.add_students, name="add_students"),
    path("<int:pk>/sinh-vien/<int:eid>/xoa/", v.remove_student, name="remove_student"),
    path("<int:pk>/sinh-vien/<int:eid>/mat-khau/", v.reset_password, name="reset_password"),
    path("<int:pk>/chuong/<int:chid>/", v.toggle_chapter, name="toggle_chapter"),
    path("<int:pk>/kiem-tra/tao/", v.test_create, name="test_create"),
    path("<int:pk>/kiem-tra/<int:aid>/", v.test_manage, name="test_manage"),
    path("<int:pk>/kiem-tra/<int:aid>/cau-hoi/them/", v.question_add, name="question_add"),
    path("<int:pk>/kiem-tra/<int:aid>/cau-hoi/chon/", v.question_pick, name="question_pick"),
    path("<int:pk>/kiem-tra/<int:aid>/cau-hoi/<int:aqid>/xoa/", v.question_remove, name="question_remove"),
    path("<int:pk>/kiem-tra/<int:aid>/xuat-ban/", v.test_publish, name="test_publish"),
    path("<int:pk>/kiem-tra/<int:aid>/xoa/", v.test_delete, name="test_delete"),
    path("<int:pk>/kiem-tra/<int:aid>/ket-qua/", v.test_results, name="test_results"),
    path("<int:pk>/kiem-tra/<int:aid>/ket-qua.csv", v.test_results_csv, name="test_results_csv"),
    path("<int:pk>/lam-bai/<int:aid>/", v.take, name="take"),
    path("<int:pk>/lam-bai/<int:aid>/vao-thi/", v.attempt, name="attempt"),
    path("<int:pk>/lam-bai/<int:aid>/ket-qua/<int:att>/", v.attempt_result, name="attempt_result"),
]
