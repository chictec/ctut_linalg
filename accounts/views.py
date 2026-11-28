from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, PasswordChangeView
from django.db.models import Avg, Count
from django.shortcuts import redirect, render

from analytics.models import TopicProgress
from assessment.models import Attempt
from courses.models import ClassSection, Enrollment
from library.models import Resource
from solver.models import SolveLog

from .models import StudentProfile, User
from .forms import ROLE_CHOICES, FirstPasswordChangeForm, RoleAuthenticationForm
from .permissions import managed_sections, researcher_required, role_required


class RoleLoginView(LoginView):
    """Trang đăng nhập có chọn vai trò; `?role=student|lecturer` chọn sẵn vai trò, `next` giữ trang người dùng đang xem."""
    authentication_form = RoleAuthenticationForm

    def get_initial(self):
        initial = super().get_initial()
        role = self.request.GET.get("role")
        if role in dict(ROLE_CHOICES):
            initial["role"] = role
        return initial


class ChangePasswordView(PasswordChangeView):
    """Đổi mật khẩu (bắt buộc ở lần đăng nhập đầu với tài khoản do giảng viên tạo)."""
    form_class = FirstPasswordChangeForm
    template_name = "registration/password_change.html"
    success_url = "/tai-khoan/dashboard/"

    def form_valid(self, form):
        resp = super().form_valid(form)
        StudentProfile.objects.filter(user=self.request.user).update(must_change_password=False)
        self.request.session.pop("must_change_password", None)
        return resp


def _verify_rate():
    """Tỷ lệ lời giải qua kiểm chứng (đếm rõ ràng: PostgreSQL không có AVG trên kiểu đúng/sai)."""
    ok = SolveLog.objects.filter(ok=True).count()
    return SolveLog.objects.filter(ok=True, verified=True).count() / ok if ok else None


@login_required
def dashboard(request):
    """Điều hướng theo vai trò."""
    return redirect({User.Role.STUDENT: "student_dashboard", User.Role.LECTURER: "lecturer_dashboard"}.get(request.user.role, "admin_dashboard"))


@role_required(User.Role.STUDENT)
def student_dashboard(request):
    u = request.user
    sections = ClassSection.objects.filter(enrollments__student=u).select_related("course")
    mastery = TopicProgress.objects.filter(student=u).select_related("topic__chapter").order_by("mastery")
    ctx = {
        "sections": sections,
        "weak_topics": mastery[:5],
        "recent_attempts": Attempt.objects.filter(student=u, submitted_at__isnull=False).select_related("assessment")[:5],
        "n_solved": SolveLog.objects.filter(user=u, ok=True).count(),
        "resources": Resource.objects.filter(status=Resource.Status.APPROVED)[:6],
    }
    return render(request, "accounts/student_dashboard.html", ctx)


@role_required(User.Role.LECTURER, User.Role.ADMIN)
def lecturer_dashboard(request):
    secs = managed_sections(request.user).select_related("course", "semester").annotate(n_students=Count("enrollments"))
    ctx = {
        "sections": secs,
        "pending_resources": Resource.objects.filter(status=Resource.Status.PENDING).count(),
        "avg_scores": Attempt.objects.filter(assessment__section__in=secs, score__isnull=False)
        .values("assessment__title").annotate(avg=Avg("score"), n=Count("id")),
    }
    return render(request, "accounts/lecturer_dashboard.html", ctx)


@role_required(User.Role.ADMIN)
def admin_dashboard(request):
    ctx = {
        "counts": {
            "Người dùng": User.objects.count(),
            "Giảng viên": User.objects.filter(role=User.Role.LECTURER).count(),
            "Sinh viên": User.objects.filter(role=User.Role.STUDENT).count(),
            "Lớp học phần": ClassSection.objects.count(),
            "Học liệu": Resource.objects.count(),
            "Lượt giải toán": SolveLog.objects.count(),
        },
        "verify_rate": _verify_rate(),
    }
    return render(request, "accounts/admin_dashboard.html", ctx)


@researcher_required
def research_dashboard(request):
    from research.models import Experiment
    exps = Experiment.objects.annotate(n_participants=Count("participants")).order_by("-id")
    return render(request, "accounts/research_dashboard.html", {"experiments": exps})
