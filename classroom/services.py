"""Nghiệp vụ lớp học (không phụ thuộc giao diện): danh sách sinh viên, tài khoản tạm, mở chương, câu hỏi, chấm bài, thống kê."""
from __future__ import annotations

import csv
import io
import re
import secrets
from dataclasses import dataclass
from datetime import timedelta
from decimal import Decimal, InvalidOperation
from fractions import Fraction
from typing import Dict, List, Optional, Tuple

from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import IntegrityError, transaction
from django.utils import timezone

from accounts.models import StudentProfile, User
from assessment.models import Assessment, AssessmentQuestion, Attempt, Question, QuestionOption, StudentAnswer
from courses.models import Chapter, ClassSection, Enrollment, SectionChapter

ALPHABET = "abcdefghjkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # bỏ ký tự dễ nhầm: 0 O 1 l I
MAX_BATCH = 200
CODE_RE = re.compile(r"^[A-Za-z0-9._-]{3,30}$")
GRACE = timedelta(seconds=30)  # độ trễ mạng được chấp nhận khi nộp bài
GRADABLE = (Question.Kind.MCQ, Question.Kind.TRUE_FALSE, Question.Kind.NUMERIC)
PASS_SCORE = Decimal("5.0")  # thang điểm 10


def gen_password(n: int = 10) -> str:
    return "".join(secrets.choice(ALPHABET) for _ in range(n))


# ------------------------------------------------------------------------------------------ danh sách sinh viên
def parse_student_list(text: str) -> Tuple[List[dict], List[dict]]:
    """Mỗi dòng: MSSV[, Họ tên[, email]] (cách nhau bằng dấu phẩy, chấm phẩy hoặc tab). Trả về (dòng hợp lệ, dòng lỗi)."""
    lines = [(i + 1, ln.strip()) for i, ln in enumerate((text or "").splitlines()) if ln.strip()]
    if not lines:
        raise ValueError("Chưa nhập danh sách sinh viên.")
    if len(lines) > MAX_BATCH:
        raise ValueError(f"Mỗi lần chỉ thêm tối đa {MAX_BATCH} sinh viên (đã nhập {len(lines)} dòng).")
    rows, errors, seen = [], [], set()
    for no, ln in lines:
        parts = [p.strip() for p in re.split(r"[,;\t]", ln)]
        code, name, email = parts[0], (parts[1] if len(parts) > 1 else ""), (parts[2] if len(parts) > 2 else "")
        err = None
        if not CODE_RE.match(code):
            err = "Mã sinh viên chỉ gồm chữ, số, dấu . _ - và dài 3–30 ký tự."
        elif code.lower() in seen:
            err = "Trùng mã sinh viên trong danh sách."
        elif len(name) > 150 or any(ord(c) < 32 for c in name):
            err = "Họ tên không hợp lệ (tối đa 150 ký tự)."
        elif email:
            try:
                validate_email(email)
            except ValidationError:
                err = "Email không hợp lệ."
        if err:
            errors.append({"line": no, "text": ln[:80], "error": err})
            continue
        seen.add(code.lower())
        rows.append({"code": code, "name": name, "email": email, "line": no})
    return rows, errors


def add_students(section: ClassSection, rows: List[dict]) -> List[dict]:
    """Ghi danh sinh viên vào lớp; tạo tài khoản (mật khẩu tạm, buộc đổi lần đầu) nếu chưa có.
    Không bao giờ sửa hoặc ghi danh tài khoản không phải sinh viên."""
    out = []
    for r in rows:
        code = r["code"]
        res = {"code": code, "name": r["name"], "status": "", "password": "", "note": ""}
        try:
            with transaction.atomic():
                profile = StudentProfile.objects.filter(student_code__iexact=code).select_related("user").first()
                user = profile.user if profile else User.objects.filter(username__iexact=code).first()
                if user is not None:
                    if user.role != User.Role.STUDENT:
                        res.update(status="error", note="Tài khoản này không thuộc nhóm sinh viên, đã bỏ qua.")
                    elif not user.is_active:
                        res.update(status="error", note="Tài khoản đã bị khóa, đã bỏ qua.")
                    else:
                        _, created = Enrollment.objects.get_or_create(section=section, student=user)
                        res.update(status="enrolled" if created else "already", name=res["name"] or user.get_full_name() or user.username,
                                   note="Đã có tài khoản, giữ nguyên mật khẩu." if created else "Đã có trong lớp.")
                else:
                    pw = gen_password()
                    user = User.objects.create_user(username=code, password=pw, role=User.Role.STUDENT, first_name=r["name"] or code, email=r["email"])
                    prof = StudentProfile.objects.get(user=user)
                    prof.student_code, prof.must_change_password = code, True
                    prof.save()
                    Enrollment.objects.create(section=section, student=user)
                    res.update(status="created", password=pw, note="Tài khoản mới: đổi mật khẩu ở lần đăng nhập đầu tiên.")
        except IntegrityError:
            res.update(status="error", password="", note="Không tạo được tài khoản (mã bị trùng).")
        out.append(res)
    return out


def reset_temp_password(student: User) -> Optional[str]:
    """Đặt lại mật khẩu tạm CHỈ khi sinh viên chưa tự đổi mật khẩu lần nào (tránh chiếm tài khoản đã được người dùng làm chủ)."""
    prof = StudentProfile.objects.filter(user=student).first()
    if prof is None or not prof.must_change_password:
        return None
    pw = gen_password()
    student.set_password(pw)
    student.save(update_fields=["password"])
    return pw


# ------------------------------------------------------------------------------------------ mở chương
def chapter_rows(section: ClassSection) -> List[dict]:
    state = {s.chapter_id: s for s in section.chapter_states.all()}
    rows = []
    for ch in Chapter.objects.filter(course=section.course).order_by("order"):
        st = state.get(ch.id)
        rows.append({"chapter": ch, "is_open": bool(st and st.is_open), "opened_at": st.opened_at if st else None})
    return rows


def set_chapter_open(section: ClassSection, chapter: Chapter, is_open: bool) -> SectionChapter:
    st, _ = SectionChapter.objects.get_or_create(section=section, chapter=chapter)
    if is_open and not st.is_open:
        st.opened_at = timezone.now()
    st.is_open = is_open
    st.save()
    return st


def open_chapter_ids(section: ClassSection) -> set:
    return set(section.chapter_states.filter(is_open=True).values_list("chapter_id", flat=True))


# ------------------------------------------------------------------------------------------ câu hỏi
def parse_number(text: str) -> Optional[Decimal]:
    """Số do sinh viên nhập: 3.5, 3,5, -2, 3/4 (có thể có khoảng trắng). Không hợp lệ → None."""
    t = (text or "").strip().replace(" ", "").replace(",", ".")
    if not t or len(t) > 40:
        return None
    try:
        if "/" in t:
            a, b = t.split("/")
            f = Fraction(Decimal(a)) / Fraction(Decimal(b))
            return Decimal(f.numerator) / Decimal(f.denominator)
        d = Decimal(t)
        return d if d.is_finite() else None
    except (InvalidOperation, ValueError, ZeroDivisionError):
        return None


def create_question(user: User, topic, kind: str, stem: str, explanation: str = "", options: Optional[List[Tuple[str, bool]]] = None,
                    value: Optional[str] = None, tolerance: str = "0") -> Question:
    """Tạo câu hỏi tự chấm (trắc nghiệm một đáp án đúng, đúng/sai, đáp án số). Ném ValidationError nếu không hợp lệ."""
    stem = (stem or "").strip()
    if not stem or len(stem) > 4000:
        raise ValidationError("Nội dung câu hỏi không được để trống (tối đa 4000 ký tự).")
    if kind not in GRADABLE:
        raise ValidationError("Chỉ hỗ trợ câu hỏi trắc nghiệm, đúng/sai hoặc đáp án số.")
    key = None
    opts: List[Tuple[str, bool]] = []
    if kind == Question.Kind.MCQ:
        opts = [(t.strip(), bool(c)) for t, c in (options or []) if t and t.strip()]
        if not 2 <= len(opts) <= 6:
            raise ValidationError("Câu trắc nghiệm cần từ 2 đến 6 phương án.")
        if sum(1 for _, c in opts if c) != 1:
            raise ValidationError("Câu trắc nghiệm phải có đúng một phương án đúng.")
        if any(len(t) > 500 for t, _ in opts):
            raise ValidationError("Mỗi phương án tối đa 500 ký tự.")
    elif kind == Question.Kind.TRUE_FALSE:
        if value not in ("true", "false"):
            raise ValidationError("Câu đúng/sai cần chọn đáp án đúng.")
        opts = [("Đúng", value == "true"), ("Sai", value == "false")]
    else:
        v, tol = parse_number(value or ""), parse_number(tolerance or "0")
        if v is None:
            raise ValidationError("Đáp án số không hợp lệ.")
        if tol is None or tol < 0:
            raise ValidationError("Sai số cho phép phải là số không âm.")
        key = {"value": str(v), "tolerance": str(tol)}
    with transaction.atomic():
        q = Question.objects.create(topic=topic, kind=kind, stem=stem, explanation=(explanation or "").strip()[:4000], answer_key=key,
                                    source=Question.Source.MANUAL, status=Question.Status.APPROVED, created_by=user)
        for i, (t, c) in enumerate(opts):
            QuestionOption.objects.create(question=q, order=i, text=t, is_correct=c)
    return q


# ------------------------------------------------------------------------------------------ làm bài và chấm bài
def window_state(a: Assessment, now=None) -> str:
    now = now or timezone.now()
    if not a.is_published:
        return "draft"
    if a.opens_at and now < a.opens_at:
        return "not_open"
    if a.closes_at and now > a.closes_at:
        return "closed"
    return "open"


def attempt_deadline(att: Attempt):
    a = att.assessment
    ends = [d for d in (att.started_at + timedelta(minutes=a.time_limit_min) if a.time_limit_min else None, a.closes_at) if d]
    return min(ends) if ends else None


def finalize_expired(att: Attempt, now=None) -> bool:
    """Nếu bài đang làm đã quá hạn (kể cả độ trễ cho phép) mà chưa nộp: đóng bài, không tính câu trả lời nào (điểm 0)."""
    now = now or timezone.now()
    dl = attempt_deadline(att)
    if att.submitted_at is None and dl is not None and now > dl + GRACE:
        _close(att, now, Decimal("0"), expired=True)
        return True
    return False


def _total_points(a: Assessment) -> Decimal:
    return sum((aq.points for aq in a.assessmentquestion_set.all()), Decimal("0"))


def _close(att: Attempt, now, earned: Decimal, expired: bool = False):
    att.submitted_at = now
    att.duration_s = max(0, int((now - att.started_at).total_seconds()))
    att.score = earned
    att.max_score = _total_points(att.assessment)
    att.save()


def start_or_resume(a: Assessment, student: User, now=None) -> Tuple[Optional[Attempt], str]:
    """Bắt đầu hoặc tiếp tục một lượt làm bài. Trả về (lượt làm, lý do nếu không được)."""
    now = now or timezone.now()
    st = window_state(a, now)
    if st != "open":
        return None, {"draft": "Bài kiểm tra chưa được xuất bản.", "not_open": "Bài kiểm tra chưa mở.", "closed": "Bài kiểm tra đã đóng."}[st]
    with transaction.atomic():
        open_att = Attempt.objects.select_for_update().filter(assessment=a, student=student, submitted_at__isnull=True).order_by("-attempt_no").first()
        if open_att:
            if finalize_expired(open_att, now):
                open_att = None
            else:
                return open_att, ""
        used = Attempt.objects.filter(assessment=a, student=student).count()
        if used >= a.max_attempts:
            return None, f"Bạn đã dùng hết {a.max_attempts} lượt làm bài."
        if not a.assessmentquestion_set.exists():
            return None, "Bài kiểm tra chưa có câu hỏi."
        return Attempt.objects.create(assessment=a, student=student, attempt_no=used + 1, started_at=now), ""


def grade_and_submit(att: Attempt, post, now=None) -> Tuple[Decimal, bool]:
    """Chấm và nộp. Trả về (điểm, có_nhận_bài). Nộp quá hạn: không nhận câu trả lời (điểm 0)."""
    now = now or timezone.now()
    with transaction.atomic():
        att = Attempt.objects.select_for_update().get(pk=att.pk)
        if att.submitted_at is not None:
            return att.score or Decimal("0"), False  # nộp lặp: giữ kết quả cũ
        dl = attempt_deadline(att)
        if dl is not None and now > dl + GRACE:
            _close(att, now, Decimal("0"), expired=True)
            return Decimal("0"), False
        earned = Decimal("0")
        for aq in att.assessment.assessmentquestion_set.select_related("question").prefetch_related("question__options"):
            q, raw = aq.question, post.get(f"q{aq.question_id}", "")
            opt, text, ok = None, "", False
            if q.kind in (Question.Kind.MCQ, Question.Kind.TRUE_FALSE):
                try:
                    opt = next((o for o in q.options.all() if o.pk == int(raw)), None)
                except (TypeError, ValueError):
                    opt = None
                ok = bool(opt and opt.is_correct)
            elif q.kind == Question.Kind.NUMERIC:
                text = str(raw)[:60]
                got, key = parse_number(text), q.answer_key or {}
                want, tol = parse_number(str(key.get("value", ""))), parse_number(str(key.get("tolerance", "0"))) or Decimal("0")
                ok = got is not None and want is not None and abs(got - want) <= tol
            sc = aq.points if ok else Decimal("0")
            earned += sc
            StudentAnswer.objects.create(attempt=att, question=q, option=opt, answer_text=text, is_correct=ok, score=sc)
        _close(att, now, earned)
        return earned, True


def to_ten(score, max_score) -> Optional[Decimal]:
    if score is None or not max_score:
        return None
    return (Decimal(score) / Decimal(max_score) * 10).quantize(Decimal("0.01"))


def answers_visible(a: Assessment, att: Attempt, now=None) -> bool:
    now = now or timezone.now()
    if att.submitted_at is None or a.show_answers == "never":
        return False
    return a.show_answers == "after_submit" or bool(a.closes_at and now > a.closes_at)


# ------------------------------------------------------------------------------------------ thống kê cho giảng viên
def best_attempts(a: Assessment) -> Dict[int, Attempt]:
    best: Dict[int, Attempt] = {}
    for att in Attempt.objects.filter(assessment=a, submitted_at__isnull=False).order_by("attempt_no"):
        cur = best.get(att.student_id)
        if cur is None or (att.score or 0) > (cur.score or 0):
            best[att.student_id] = att
    return best


def results(a: Assessment, section: ClassSection) -> dict:
    """Kết quả của bài kiểm tra theo lớp: từng sinh viên (lượt tốt nhất), tóm tắt, tỉ lệ đúng từng câu."""
    students = [e.student for e in section.enrollments.select_related("student").order_by("student__username")] if hasattr(section, "enrollments") else \
        [e.student for e in Enrollment.objects.filter(section=section).select_related("student").order_by("student__username")]
    best = best_attempts(a)
    used = {}
    for s_id in Attempt.objects.filter(assessment=a).values_list("student_id", flat=True):
        used[s_id] = used.get(s_id, 0) + 1
    rows, scores = [], []
    for s in students:
        att = best.get(s.id)
        sc = to_ten(att.score, att.max_score) if att else None
        if sc is not None:
            scores.append(sc)
        rows.append({"student": s, "attempts": used.get(s.id, 0), "score": sc, "submitted_at": att.submitted_at if att else None, "duration_s": att.duration_s if att else None})
    per_q = []
    for aq in a.assessmentquestion_set.select_related("question"):
        ans = StudentAnswer.objects.filter(attempt__in=[b.pk for b in best.values()], question=aq.question)
        n = ans.count()
        right = ans.filter(is_correct=True).count()
        per_q.append({"order": aq.order, "question": aq.question, "n": n, "right": right, "rate": (Decimal(right) / n * 100).quantize(Decimal("0.1")) if n else None})
    n_all = len(students)
    summary = {"students": n_all, "submitted": len(scores), "not_submitted": n_all - len(scores),
               "mean": (sum(scores) / len(scores)).quantize(Decimal("0.01")) if scores else None,
               "min": min(scores) if scores else None, "max": max(scores) if scores else None,
               "pass_rate": (Decimal(sum(1 for x in scores if x >= PASS_SCORE)) / len(scores) * 100).quantize(Decimal("0.1")) if scores else None}
    return {"rows": rows, "summary": summary, "per_question": per_q}


def csv_safe(v) -> str:
    """Chống chèn công thức khi mở CSV bằng Excel: ô bắt đầu bằng = + - @ (hoặc tab/CR) được thêm dấu nháy đơn."""
    s = "" if v is None else str(v)
    return "'" + s if s[:1] in ("=", "+", "-", "@", "\t", "\r") else s


def results_csv(a: Assessment, section: ClassSection) -> str:
    res = results(a, section)
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["Mã sinh viên", "Họ tên", "Số lượt đã làm", "Điểm cao nhất (thang 10)", "Nộp lúc", "Thời gian làm (giây)"])
    for r in res["rows"]:
        s = r["student"]
        w.writerow([csv_safe(s.username), csv_safe(s.get_full_name()), r["attempts"], "" if r["score"] is None else r["score"],
                    r["submitted_at"].strftime("%Y-%m-%d %H:%M") if r["submitted_at"] else "", r["duration_s"] if r["duration_s"] is not None else ""])
    return buf.getvalue()
