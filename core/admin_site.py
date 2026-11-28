"""Hàm gọi lại cho giao diện Unfold: nhãn môi trường và dữ liệu bảng điều khiển theo vai trò."""
import json
from collections import Counter
from datetime import datetime, time, timedelta

from django.conf import settings
from django.db.models import Avg, Count
from django.urls import NoReverseMatch, reverse
from django.utils import timezone

from .admin_base import is_global


def environment_callback(request):
    return ["Phát triển", "warning"] if settings.DEBUG else ["Sản xuất", "success"]


def _url(name, *args):
    try:
        return reverse(name, args=args)
    except NoReverseMatch:
        return None


def _shortcuts(user):
    items = [("Thêm câu hỏi", "assessment", "question", "add"), ("Tạo bài kiểm tra", "assessment", "assessment", "add"),
             ("Thêm học liệu", "library", "resource", "add"), ("Thêm bài học", "courses", "lesson", "add"),
             ("Lớp học phần", "courses", "classsection", "changelist"), ("Thực nghiệm", "research", "experiment", "changelist")]
    out = []
    for label, app, model, kind in items:
        perm = "add" if kind == "add" else "view"
        if user.has_perm(f"{app}.{perm}_{model}"):
            out.append({"label": label, "url": _url(f"admin:{app}_{model}_{kind}")})
    return out


def _solve_chart(days=14):
    """Đếm lượt giải theo ngày bằng Python (tránh hàm ngày của MySQL cần bảng múi giờ chưa nạp)."""
    from solver.models import SolveLog
    today = timezone.localdate()
    start = today - timedelta(days=days - 1)
    since = timezone.make_aware(datetime.combine(start, time.min))
    counts = Counter(timezone.localtime(t).date() for t in SolveLog.objects.filter(created_at__gte=since).values_list("created_at", flat=True))
    labels = [(start + timedelta(days=i)) for i in range(days)]
    return json.dumps({"labels": [d.strftime("%d/%m") for d in labels],
                       "datasets": [{"label": "Lượt giải toán", "data": [counts.get(d, 0) for d in labels],
                                     "backgroundColor": "rgb(37 99 235)", "borderRadius": 4}]})


def dashboard_callback(request, context):
    from accounts.models import User
    from assessment.models import Assessment, Attempt, Question
    from courses.models import ClassSection, Enrollment
    from library.models import Resource
    from solver.models import SolveLog

    user = request.user
    kpis, pending = [], []
    if is_global(user):
        ok = SolveLog.objects.filter(ok=True).count()
        verified = SolveLog.objects.filter(ok=True, verified=True).count()
        kpis = [
            {"label": "Sinh viên", "value": User.objects.filter(role="student").count(), "href": _url("admin:accounts_user_changelist")},
            {"label": "Giảng viên", "value": User.objects.filter(role="lecturer").count()},
            {"label": "Lớp học phần đang mở", "value": ClassSection.objects.filter(is_active=True).count(),
             "href": _url("admin:courses_classsection_changelist")},
            {"label": "Câu hỏi đã duyệt", "value": Question.objects.filter(status="approved").count()},
            {"label": "Lượt giải toán", "value": SolveLog.objects.count(),
             "hint": f"{round(100 * verified / ok)}% qua kiểm chứng" if ok else "Chưa có dữ liệu"},
            {"label": "Học liệu chờ duyệt", "value": Resource.objects.filter(status="pending").count()},
        ]
        pending = [{"title": r.title, "url": _url("admin:library_resource_change", r.pk)}
                   for r in Resource.objects.filter(status="pending").order_by("-created_at")[:5]]
    elif user.has_perm("courses.view_classsection"):
        secs = ClassSection.objects.filter(lecturer=user)
        att = Attempt.objects.filter(assessment__section__in=secs, score__isnull=False)
        avg = att.aggregate(a=Avg("score"))["a"]
        kpis = [
            {"label": "Lớp của tôi", "value": secs.count(), "href": _url("admin:courses_classsection_changelist")},
            {"label": "Sinh viên trong các lớp", "value": Enrollment.objects.filter(section__in=secs).count()},
            {"label": "Bài kiểm tra của tôi", "value": Assessment.objects.filter(created_by=user).count()},
            {"label": "Lượt làm bài", "value": att.count(), "hint": f"Điểm TB {avg:.2f}" if avg is not None else "Chưa có bài nộp"},
            {"label": "Câu hỏi của tôi", "value": Question.objects.filter(created_by=user).count()},
        ]
    context.update({
        "kpis": kpis, "pending": pending, "shortcuts": _shortcuts(user),
        "chart": _solve_chart() if is_global(user) else None,
        "role_label": "Quản trị viên" if is_global(user) else "Giảng viên",
    })
    return context
