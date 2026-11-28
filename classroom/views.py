"""Giao diện lớp học: giảng viên tạo lớp, thêm sinh viên, mở chương, tạo và xem kết quả bài kiểm tra; sinh viên học và làm bài."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError
from django.db.models import Count, Q
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST

from accounts.models import User
from assessment.models import Assessment, AssessmentQuestion, Attempt, Question, StudentAnswer
from courses.models import Chapter, ClassSection, Enrollment, Topic

from . import services as S
from .forms import AssessmentForm, ClassForm, QuestionForm
from .permissions import is_lecturer, lecturer_required, section_for_lecturer, section_for_student


def _assessment(section, aid) -> Assessment:
    return get_object_or_404(Assessment.objects.select_related("chapter"), pk=aid, section=section)


# ================================================================== trang chủ lớp học (theo vai trò)
@login_required
def index(request):
    u = request.user
    if is_lecturer(u):
        qs = ClassSection.objects.select_related("course", "semester")
        if not (u.is_superuser or u.role == User.Role.ADMIN):
            qs = qs.filter(lecturer=u)
        classes = qs.annotate(n_students=Count("enrollments", distinct=True), n_open=Count("chapter_states", filter=Q(chapter_states__is_open=True), distinct=True)).order_by("-id")
        return render(request, "classroom/index_lecturer.html", {"classes": classes, "form": ClassForm()})
    sections = ClassSection.objects.filter(enrollments__student=u, is_active=True).select_related("course", "semester", "lecturer").distinct().order_by("-id")
    rows = []
    for s in sections:
        open_ids = S.open_chapter_ids(s)
        pending = [a for a in Assessment.objects.filter(section=s, is_published=True, chapter_id__in=open_ids) if S.window_state(a) == "open"
                   and Attempt.objects.filter(assessment=a, student=u).count() < a.max_attempts]
        rows.append({"section": s, "n_open": len(open_ids), "pending": pending})
    return render(request, "classroom/index_student.html", {"rows": rows})


@lecturer_required
@require_POST
def create_class(request):
    form = ClassForm(request.POST)
    if not form.is_valid():
        for errs in form.errors.values():
            for e in errs:
                messages.error(request, e)
        return redirect("classroom:index")
    d = form.cleaned_data
    try:
        sec = ClassSection.objects.create(course=d["course"], semester=d["semester"], code=d["code"], lecturer=request.user)
    except IntegrityError:
        messages.error(request, "Không tạo được lớp (mã lớp bị trùng).")
        return redirect("classroom:index")
    messages.success(request, f"Đã tạo lớp {sec.code}. Hãy thêm sinh viên và mở chương khi bắt đầu dạy.")
    return redirect("classroom:detail", pk=sec.pk)


# ================================================================== chi tiết lớp
@login_required
def detail(request, pk):
    if is_lecturer(request.user):
        return _lecturer_detail(request, section_for_lecturer(request, pk))
    return _student_detail(request, section_for_student(request, pk))


def _lecturer_detail(request, section):
    tab = request.GET.get("tab", "sinh-vien")
    tab = tab if tab in ("sinh-vien", "chuong", "kiem-tra") else "sinh-vien"
    ctx = {"section": section, "tab": tab, "chapters": S.chapter_rows(section)}
    ctx["enrollments"] = list(Enrollment.objects.filter(section=section).select_related("student", "student__student_profile") if hasattr(User, "student_profile")
                              else Enrollment.objects.filter(section=section).select_related("student"))
    from accounts.models import StudentProfile
    temp = set(StudentProfile.objects.filter(user__in=[e.student_id for e in ctx["enrollments"]], must_change_password=True).values_list("user_id", flat=True))
    for e in ctx["enrollments"]:
        e.has_temp_password = e.student_id in temp
    tests = []
    for a in Assessment.objects.filter(section=section).select_related("chapter").order_by("chapter__order", "id"):
        tests.append({"a": a, "state": S.window_state(a), "n_q": a.assessmentquestion_set.count(), "n_att": Attempt.objects.filter(assessment=a).count()})
    ctx["tests"] = tests
    return render(request, "classroom/detail_lecturer.html", ctx)


def _student_detail(request, section):
    u = request.user
    open_ids = S.open_chapter_ids(section)
    chapters = []
    for row in S.chapter_rows(section):
        ch = row["chapter"]
        item = {"chapter": ch, "is_open": ch.id in open_ids, "topics": list(Topic.objects.filter(chapter=ch)), "tests": []}
        if item["is_open"]:
            for a in Assessment.objects.filter(section=section, chapter=ch, is_published=True).order_by("id"):
                used = Attempt.objects.filter(assessment=a, student=u, submitted_at__isnull=False).count()
                best = S.best_attempts(a).get(u.id)
                item["tests"].append({"a": a, "state": S.window_state(a), "used": used, "best": S.to_ten(best.score, best.max_score) if best else None})
        chapters.append(item)
    return render(request, "classroom/detail_student.html", {"section": section, "chapters": chapters})


# ================================================================== sinh viên trong lớp
@lecturer_required
@require_POST
def add_students(request, pk):
    section = section_for_lecturer(request, pk)
    try:
        rows, errors = S.parse_student_list(request.POST.get("students", ""))
    except ValueError as e:
        messages.error(request, str(e))
        return redirect(f"/lop-hoc/{section.pk}/?tab=sinh-vien")
    report = S.add_students(section, rows)
    resp = render(request, "classroom/credentials.html", {"section": section, "report": report, "parse_errors": errors,
                                                           "n_created": sum(1 for r in report if r["status"] == "created")})
    resp["Cache-Control"] = "no-store"  # trang có mật khẩu tạm: không lưu bộ nhớ đệm
    return resp


@lecturer_required
@require_POST
def remove_student(request, pk, eid):
    section = section_for_lecturer(request, pk)
    e = get_object_or_404(Enrollment, pk=eid, section=section)
    name = e.student.get_full_name() or e.student.username
    e.delete()  # chỉ rút khỏi lớp; tài khoản và kết quả làm bài vẫn giữ nguyên
    messages.success(request, f"Đã rút {name} khỏi lớp (tài khoản và kết quả cũ vẫn được giữ).")
    return redirect(f"/lop-hoc/{section.pk}/?tab=sinh-vien")


@lecturer_required
@require_POST
def reset_password(request, pk, eid):
    section = section_for_lecturer(request, pk)
    e = get_object_or_404(Enrollment.objects.select_related("student"), pk=eid, section=section)
    pw = S.reset_temp_password(e.student)
    if pw is None:
        messages.error(request, "Chỉ đặt lại được mật khẩu của tài khoản chưa đổi mật khẩu lần nào. Sinh viên đã đổi mật khẩu cần liên hệ quản trị viên.")
        return redirect(f"/lop-hoc/{section.pk}/?tab=sinh-vien")
    report = [{"code": e.student.username, "name": e.student.get_full_name(), "status": "created", "password": pw, "note": "Mật khẩu tạm mới."}]
    resp = render(request, "classroom/credentials.html", {"section": section, "report": report, "parse_errors": [], "n_created": 1})
    resp["Cache-Control"] = "no-store"
    return resp


# ================================================================== mở / đóng chương
@lecturer_required
@require_POST
def toggle_chapter(request, pk, chid):
    section = section_for_lecturer(request, pk)
    chapter = get_object_or_404(Chapter, pk=chid, course=section.course)
    action = request.POST.get("action")
    if action not in ("open", "close"):
        raise PermissionDenied
    S.set_chapter_open(section, chapter, action == "open")
    messages.success(request, f"Đã {'mở' if action == 'open' else 'đóng'} chương {chapter.order}: {chapter.title}.")
    return redirect(f"/lop-hoc/{section.pk}/?tab=chuong")


# ================================================================== bài kiểm tra (giảng viên)
@lecturer_required
def test_create(request, pk):
    section = section_for_lecturer(request, pk)
    form = AssessmentForm(section, request.POST or None, initial={"chapter": request.GET.get("chuong") or None})
    if request.method == "POST" and form.is_valid():
        a = form.save(commit=False)
        a.section, a.created_by, a.purpose, a.is_published = section, request.user, Assessment.Purpose.FORMATIVE, False
        a.save()
        messages.success(request, "Đã tạo bài kiểm tra (nháp). Thêm câu hỏi rồi xuất bản để sinh viên làm bài.")
        return redirect("classroom:test_manage", pk=section.pk, aid=a.pk)
    return render(request, "classroom/test_form.html", {"section": section, "form": form})


@lecturer_required
def test_manage(request, pk, aid):
    section = section_for_lecturer(request, pk)
    a = _assessment(section, aid)
    has_attempts = Attempt.objects.filter(assessment=a).exists()
    qform = QuestionForm(a.chapter, initial={"kind": "mcq"})
    in_test = set(a.assessmentquestion_set.values_list("question_id", flat=True))
    bank = []
    if a.chapter_id:
        bank = list(Question.objects.filter(topic__chapter=a.chapter, status=Question.Status.APPROVED, kind__in=S.GRADABLE)
                    .exclude(pk__in=in_test).select_related("topic").order_by("topic__order", "id")[:60])
    items = list(a.assessmentquestion_set.select_related("question", "question__topic").prefetch_related("question__options").order_by("order"))
    return render(request, "classroom/test_manage.html", {"section": section, "a": a, "items": items, "bank": bank, "qform": qform, "has_attempts": has_attempts,
                                                           "state": S.window_state(a), "total": sum(i.points for i in items)})


def _locked(request, section, a):
    if Attempt.objects.filter(assessment=a).exists():
        messages.error(request, "Bài kiểm tra đã có sinh viên làm nên không thể thay đổi câu hỏi (để điểm số luôn công bằng).")
        return True
    return False


@lecturer_required
@require_POST
def question_add(request, pk, aid):
    section = section_for_lecturer(request, pk)
    a = _assessment(section, aid)
    if _locked(request, section, a) or not a.chapter_id:
        return redirect("classroom:test_manage", pk=section.pk, aid=a.pk)
    form = QuestionForm(a.chapter, request.POST)
    if form.is_valid():
        d = form.cleaned_data
        try:
            q = S.create_question(request.user, d["topic"], d["kind"], d["stem"], d["explanation"], options=form.options(),
                                  value=(d["tf_value"] if d["kind"] == "true_false" else d["value"]), tolerance=d["tolerance"] or "0")
            AssessmentQuestion.objects.create(assessment=a, question=q, order=a.assessmentquestion_set.count(), points=1)
            messages.success(request, "Đã thêm câu hỏi vào bài kiểm tra.")
        except ValidationError as e:
            messages.error(request, "; ".join(e.messages))
    else:
        messages.error(request, "Biểu mẫu câu hỏi chưa hợp lệ: " + "; ".join(f"{k}: {' '.join(v)}" for k, v in form.errors.items()))
    return redirect("classroom:test_manage", pk=section.pk, aid=a.pk)


@lecturer_required
@require_POST
def question_pick(request, pk, aid):
    section = section_for_lecturer(request, pk)
    a = _assessment(section, aid)
    if _locked(request, section, a) or not a.chapter_id:
        return redirect("classroom:test_manage", pk=section.pk, aid=a.pk)
    ids = [int(x) for x in request.POST.getlist("q") if x.isdigit()][:60]
    qs = Question.objects.filter(pk__in=ids, topic__chapter=a.chapter, status=Question.Status.APPROVED, kind__in=S.GRADABLE)  # chỉ câu cùng chương, đã duyệt, tự chấm được
    added = 0
    for q in qs:
        _, created = AssessmentQuestion.objects.get_or_create(assessment=a, question=q, defaults={"order": a.assessmentquestion_set.count(), "points": 1})
        added += created
    messages.success(request, f"Đã thêm {added} câu hỏi từ ngân hàng.")
    return redirect("classroom:test_manage", pk=section.pk, aid=a.pk)


@lecturer_required
@require_POST
def question_remove(request, pk, aid, aqid):
    section = section_for_lecturer(request, pk)
    a = _assessment(section, aid)
    if not _locked(request, section, a):
        get_object_or_404(AssessmentQuestion, pk=aqid, assessment=a).delete()
        for i, aq in enumerate(a.assessmentquestion_set.order_by("order", "id")):
            if aq.order != i:
                aq.order = i
                aq.save(update_fields=["order"])
        messages.success(request, "Đã bỏ câu hỏi khỏi bài kiểm tra.")
    return redirect("classroom:test_manage", pk=section.pk, aid=a.pk)


@lecturer_required
@require_POST
def test_publish(request, pk, aid):
    section = section_for_lecturer(request, pk)
    a = _assessment(section, aid)
    want = request.POST.get("action") == "publish"
    if want and not a.assessmentquestion_set.exists():
        messages.error(request, "Chưa có câu hỏi nào nên chưa xuất bản được.")
    else:
        a.is_published = want
        a.save(update_fields=["is_published"])
        messages.success(request, "Đã xuất bản: sinh viên làm được bài trong khung giờ và khi chương đã mở." if want else "Đã hủy xuất bản.")
    return redirect("classroom:test_manage", pk=section.pk, aid=a.pk)


@lecturer_required
@require_POST
def test_delete(request, pk, aid):
    section = section_for_lecturer(request, pk)
    a = _assessment(section, aid)
    if Attempt.objects.filter(assessment=a).exists():
        messages.error(request, "Bài đã có sinh viên làm nên không xóa được (hãy hủy xuất bản nếu không muốn sinh viên làm tiếp).")
        return redirect("classroom:test_manage", pk=section.pk, aid=a.pk)
    a.delete()
    messages.success(request, "Đã xóa bài kiểm tra.")
    return redirect(f"/lop-hoc/{section.pk}/?tab=kiem-tra")


@lecturer_required
def test_results(request, pk, aid):
    section = section_for_lecturer(request, pk)
    a = _assessment(section, aid)
    return render(request, "classroom/results.html", {"section": section, "a": a, "res": S.results(a, section), "pass_score": S.PASS_SCORE})


@lecturer_required
def test_results_csv(request, pk, aid):
    section = section_for_lecturer(request, pk)
    a = _assessment(section, aid)
    resp = HttpResponse("\ufeff" + S.results_csv(a, section), content_type="text/csv; charset=utf-8")  # BOM để Excel đọc đúng tiếng Việt
    resp["Content-Disposition"] = f'attachment; filename="ket-qua-{section.pk}-{a.pk}.csv"'
    resp["Cache-Control"] = "no-store"
    return resp


# ================================================================== làm bài (sinh viên)
def _student_test(request, pk, aid):
    """Sinh viên chỉ làm được bài đã xuất bản của lớp mình, và (nếu bài gắn chương) khi chương đã được mở."""
    section = section_for_student(request, pk)
    a = get_object_or_404(Assessment.objects.select_related("chapter"), pk=aid, section=section, is_published=True)
    if a.chapter_id and a.chapter_id not in S.open_chapter_ids(section):
        raise Http404
    return section, a


@login_required
def take(request, pk, aid):
    section, a = _student_test(request, pk, aid)
    u = request.user
    if request.method == "POST":
        att, why = S.start_or_resume(a, u)
        if att is None:
            messages.error(request, why)
            return redirect("classroom:take", pk=section.pk, aid=a.pk)
        return redirect("classroom:attempt", pk=section.pk, aid=a.pk)
    for att in Attempt.objects.filter(assessment=a, student=u, submitted_at__isnull=True):
        S.finalize_expired(att)
    attempts = list(Attempt.objects.filter(assessment=a, student=u).order_by("attempt_no"))
    for at in attempts:
        at.ten = S.to_ten(at.score, at.max_score)
        at.show = S.answers_visible(a, at)
    open_att = next((at for at in attempts if at.submitted_at is None), None)
    return render(request, "classroom/take_info.html", {"section": section, "a": a, "state": S.window_state(a), "attempts": attempts, "open_att": open_att,
                                                        "left": a.max_attempts - len(attempts), "n_q": a.assessmentquestion_set.count()})


@never_cache
@login_required
def attempt(request, pk, aid):
    section, a = _student_test(request, pk, aid)
    u = request.user
    att = Attempt.objects.filter(assessment=a, student=u, submitted_at__isnull=True).order_by("-attempt_no").first()
    if att is None:
        return redirect("classroom:take", pk=section.pk, aid=a.pk)
    if S.finalize_expired(att):
        messages.error(request, "Hết thời gian làm bài: bài làm quá hạn không được tính.")
        return redirect("classroom:take", pk=section.pk, aid=a.pk)
    if request.method == "POST":
        _, accepted = S.grade_and_submit(att, request.POST)
        if not accepted:
            messages.error(request, "Bài nộp quá hạn nên không được tính.")
            return redirect("classroom:take", pk=section.pk, aid=a.pk)
        return redirect("classroom:attempt_result", pk=section.pk, aid=a.pk, att=att.pk)
    items = list(a.assessmentquestion_set.select_related("question").prefetch_related("question__options").order_by("order"))
    # Chỉ gửi nội dung câu hỏi và văn bản phương án; KHÔNG gửi is_correct hay đáp án.
    qs = [{"n": i + 1, "id": it.question_id, "stem": it.question.stem, "kind": it.question.kind, "points": it.points,
           "options": [{"id": o.pk, "text": o.text} for o in it.question.options.all()]} for i, it in enumerate(items)]
    dl = S.attempt_deadline(att)
    return render(request, "classroom/take.html", {"section": section, "a": a, "att": att, "qs": qs, "deadline": dl.isoformat() if dl else ""})


@never_cache
@login_required
def attempt_result(request, pk, aid, att):
    section, a = _student_test(request, pk, aid)
    at = get_object_or_404(Attempt, pk=att, assessment=a, student=request.user, submitted_at__isnull=False)
    show = S.answers_visible(a, at)
    detail = []
    if show:
        by_q = {sa.question_id: sa for sa in StudentAnswer.objects.filter(attempt=at).select_related("option")}
        for it in a.assessmentquestion_set.select_related("question").prefetch_related("question__options").order_by("order"):
            q, sa = it.question, by_q.get(it.question_id)
            correct = ", ".join(o.text for o in q.options.all() if o.is_correct) if q.kind != Question.Kind.NUMERIC else (q.answer_key or {}).get("value", "")
            given = (sa.option.text if sa and sa.option else (sa.answer_text if sa else "")) or "(bỏ trống)"
            detail.append({"stem": q.stem, "given": given, "correct": correct, "ok": bool(sa and sa.is_correct), "explanation": q.explanation})
    return render(request, "classroom/attempt_result.html", {"section": section, "a": a, "at": at, "ten": S.to_ten(at.score, at.max_score), "show": show, "detail": detail,
                                                            "policy": a.get_show_answers_display()})
