"""Nạp dữ liệu nền của học phần CB003 – Đại số tuyến tính theo đề cương chi tiết (v1).

Chạy lặp lại an toàn (idempotent). Tùy chọn --demo tạo tài khoản mẫu với mật khẩu ngẫu nhiên (in ra một lần).
"""
import secrets

from django.core.management.base import BaseCommand
from django.db import transaction

from accounts.models import User
from visualization.engine.catalog import TEMPLATES as CATALOG
from courses.models import CLO, Chapter, ChapterCLO, ClassSection, Course, Enrollment, Semester, Topic
from solver.models import ProblemType
from visualization.models import VizTemplate

CLOS = [
    ("CLO1", "Hiểu các khái niệm cơ bản của ma trận, phép toán ma trận, định thức và tính chất, phương pháp tính định thức, ma trận nghịch đảo và phương pháp tìm, hạng của ma trận.", "Kiến thức", 1),
    ("CLO2", "Áp dụng biến đổi sơ cấp ma trận và các dạng hệ phương trình tuyến tính: Cramer, tổng quát, thuần nhất, chuẩn.", "Kiến thức", 2),
    ("CLO3", "Vận dụng kiến thức không gian vectơ, cơ sở, hạng của hệ vectơ; phép biến đổi tuyến tính, ma trận của phép biến đổi, chéo hóa ma trận, dạng toàn phương.", "Kiến thức", 3),
    ("CLO4", "Ứng dụng kiến thức giải bài tập cơ bản: phép toán ma trận, định thức, ma trận nghịch đảo, hạng, giải và biện luận hệ có tham số, không gian con, cơ sở, tọa độ.", "Kỹ năng", 3),
    ("CLO5", "Tự phát triển và hoàn thiện kiến thức; phát huy tư duy toán học vào các vấn đề khác.", "Mức tự chủ và trách nhiệm", 2),
]

CHAPTERS = [
    (1, "Ma trận và định thức", ["Ma trận", "Định thức", "Ma trận nghịch đảo của ma trận vuông", "Hạng của ma trận"], "IIIRR"),
    (2, "Hệ phương trình tuyến tính", ["Khái niệm chung", "Hệ phương trình tương đương", "Hệ phương trình Cramer",
                                       "Hệ phương trình tuyến tính tổng quát", "Hệ phương trình tuyến tính thuần nhất",
                                       "Hệ phương trình tuyến tính chuẩn"], "MRRII"),
    (3, "Không gian vectơ Rⁿ", ["Định nghĩa và các tính chất", "Độc lập tuyến tính và phụ thuộc tuyến tính", "Hạng của một hệ vectơ",
                                "Cơ sở và số chiều", "Không gian vectơ con", "Tọa độ của vectơ đối với các cơ sở khác nhau trong Rⁿ"], "IRRRI"),
    (4, "Phép biến đổi tuyến tính", ["Định nghĩa và tính chất", "Ma trận của phép biến đổi tuyến tính", "Giá trị riêng và vectơ riêng",
                                     "Chéo hóa ma trận", "Dạng song tuyến tính và dạng toàn phương"], "MRRMM"),
]

# (slug, tiêu đề, loại, chương, mục)
# Hợp đồng tham số của các mẫu trực quan hóa do engine Module 2 sở hữu (visualization/engine/catalog.py)
VIZ = [(slug, t["title"], t["kind"], t["topic"], t["schema"], t["defaults"]) for slug, t in CATALOG.items()]


# (mã dạng bài của solver, tên, (chương, mục)) – gán dạng bài vào chủ đề tương ứng
PROBLEM_TYPES = [
    ("determinant", "Tính định thức", (1, 2)),
    ("inverse", "Ma trận nghịch đảo", (1, 3)),
    ("rank", "Hạng của ma trận", (1, 4)),
    ("system", "Giải hệ phương trình tuyến tính", (2, 4)),
    ("independence", "Độc lập tuyến tính, cơ sở, số chiều", (3, 2)),
    ("eigen", "Trị riêng, vector riêng, chéo hóa", (4, 3)),
    ("matrix_expr", "Phép toán ma trận", (1, 1)),
    ("parametric", "Giải và biện luận hệ có tham số", (2, 4)),
    ("coordinates", "Tọa độ của vector theo cơ sở", (3, 6)),
    ("basis_change", "Ma trận chuyển cơ sở", (3, 6)),
    ("subspace", "Không gian con (chứng minh, cơ sở, số chiều)", (3, 5)),
    ("linear_map", "Ma trận, nhân và ảnh của phép biến đổi tuyến tính", (4, 2)),
    ("quadratic", "Dạng toàn phương: dạng chính tắc, phân loại", (4, 5)),
]


class Command(BaseCommand):
    help = "Nạp học phần CB003, CLO, chương/mục, ma trận I-R-M và danh mục mẫu trực quan hóa."

    def add_arguments(self, parser):
        parser.add_argument("--demo", action="store_true", help="Tạo 1 giảng viên, 2 sinh viên và 1 lớp mẫu (mật khẩu ngẫu nhiên).")

    @transaction.atomic
    def handle(self, *args, **opts):
        course, _ = Course.objects.update_or_create(code="CB003", defaults={"name": "Đại số tuyến tính", "credits": 2})
        clo_objs = []
        for code, desc, domain, bloom in CLOS:
            o, _ = CLO.objects.update_or_create(course=course, code=code, defaults={"description": desc, "domain": domain, "bloom_level": bloom})
            clo_objs.append(o)
        for order, title, topics, levels in CHAPTERS:
            ch, _ = Chapter.objects.update_or_create(course=course, order=order, defaults={"title": title})
            for i, t in enumerate(topics, 1):
                Topic.objects.update_or_create(chapter=ch, order=i, defaults={"title": t})
            for clo, lv in zip(clo_objs, levels):
                ChapterCLO.objects.update_or_create(chapter=ch, clo=clo, defaults={"level": lv})
        for slug, title, kind, (c, t), schema, defaults_ in VIZ:
            topic = Topic.objects.get(chapter__course=course, chapter__order=c, order=t)
            VizTemplate.objects.update_or_create(slug=slug, defaults={
                "title": title, "kind": kind, "topic": topic, "param_schema": schema, "default_params": defaults_})
        for code, name, (c, t) in PROBLEM_TYPES:
            topic = Topic.objects.get(chapter__course=course, chapter__order=c, order=t)
            ProblemType.objects.update_or_create(code=code, defaults={"name": name, "topic": topic})
        self.stdout.write(self.style.SUCCESS(
            f"Đã nạp {course}: {course.clos.count()} CLO, {course.chapters.count()} chương, "
            f"{Topic.objects.filter(chapter__course=course).count()} mục, {VizTemplate.objects.count()} mẫu trực quan hóa, {ProblemType.objects.count()} dạng bài."))

        if opts["demo"]:
            self._demo(course)

    def _demo(self, course):
        creds = []

        def user(username, role, **kw):
            u, created = User.objects.get_or_create(username=username, defaults={"role": role, **kw})
            if created:
                pw = secrets.token_urlsafe(9)
                u.set_password(pw)
                u.save()
                creds.append((username, pw))
            return u

        lec = user("gv_demo", User.Role.LECTURER, first_name="Giảng viên", last_name="Mẫu", is_researcher=True)
        lec.lecturer_profile.staff_code = "GVDEMO"
        lec.lecturer_profile.save()
        sem, _ = Semester.objects.get_or_create(code="demo", defaults={"name": "Học kỳ mẫu", "is_current": False})
        sec, _ = ClassSection.objects.get_or_create(code="CB003-DEMO", defaults={"course": course, "semester": sem, "lecturer": lec})
        for i in (1, 2):
            s = user(f"sv_demo{i}", User.Role.STUDENT, first_name="Sinh viên", last_name=f"Mẫu {i}")
            s.student_profile.student_code = f"SVDEMO{i}"
            s.student_profile.save()
            Enrollment.objects.get_or_create(section=sec, student=s)
        for u, pw in creds:
            self.stdout.write(f"  tài khoản mẫu: {u} / {pw}")
        if not creds:
            self.stdout.write("  tài khoản mẫu đã tồn tại, không đổi mật khẩu.")
