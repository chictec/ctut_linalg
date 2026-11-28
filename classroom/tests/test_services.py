"""Nghiệp vụ lớp học: danh sách sinh viên, tài khoản tạm, mở chương, câu hỏi, chấm bài, thống kê."""
from datetime import timedelta
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import SimpleTestCase
from django.utils import timezone

from accounts.models import StudentProfile, User
from assessment.models import Attempt, StudentAnswer
from classroom import services as S
from courses.models import Enrollment

from .base import World


class ParseListTests(SimpleTestCase):
    def test_valid_separators_and_optional_columns(self):
        rows, errs = S.parse_student_list("B2012345, Nguyễn Văn An, an@ctut.edu.vn\nB2012346;Trần Thị Bình\nB2012347\tLê Văn C\nB2012348")
        self.assertEqual([r["code"] for r in rows], ["B2012345", "B2012346", "B2012347", "B2012348"])
        self.assertEqual(rows[0]["name"], "Nguyễn Văn An")
        self.assertEqual(rows[0]["email"], "an@ctut.edu.vn")
        self.assertEqual(errs, [])

    def test_errors_are_reported_per_line_and_valid_lines_survive(self):
        rows, errs = S.parse_student_list("OK123\nab\nB 2012\nOK123\nX9999, Tên, khong-phai-email\nGOOD456, Tên tốt")
        self.assertEqual([r["code"] for r in rows], ["OK123", "GOOD456"])
        self.assertEqual([e["line"] for e in errs], [2, 3, 4, 5])
        self.assertIn("Trùng", errs[2]["error"])
        self.assertIn("Email", errs[3]["error"])

    def test_empty_and_oversized_lists_are_rejected(self):
        for bad in ("", "   \n  \n"):
            with self.assertRaises(ValueError):
                S.parse_student_list(bad)
        with self.assertRaises(ValueError):
            S.parse_student_list("\n".join(f"SV{i:05d}" for i in range(S.MAX_BATCH + 1)))
        rows, _ = S.parse_student_list("\n".join(f"SV{i:05d}" for i in range(S.MAX_BATCH)))
        self.assertEqual(len(rows), S.MAX_BATCH)


class AddStudentsTests(World):
    def run_add(self, text, section=None):
        rows, errs = S.parse_student_list(text)
        self.assertEqual(errs, [])
        return S.add_students(section or self.sec, rows)

    def test_new_account_is_student_with_hashed_temp_password_and_forced_change(self):
        res = self.run_add("B2012345, Nguyễn Văn An, an@ctut.edu.vn")[0]
        self.assertEqual(res["status"], "created")
        u = User.objects.get(username="B2012345")
        self.assertEqual((u.role, u.first_name, u.email, u.is_staff, u.is_superuser), ("student", "Nguyễn Văn An", "an@ctut.edu.vn", False, False))
        self.assertTrue(u.check_password(res["password"]))
        self.assertNotEqual(u.password, res["password"])  # đã băm
        self.assertEqual(len(res["password"]), 10)
        prof = StudentProfile.objects.get(user=u)
        self.assertTrue(prof.must_change_password)
        self.assertEqual(prof.student_code, "B2012345")
        self.assertTrue(Enrollment.objects.filter(section=self.sec, student=u).exists())

    def test_temp_passwords_are_unique_and_unambiguous(self):
        res = self.run_add("\n".join(f"SV{i:04d}" for i in range(30)))
        pws = [r["password"] for r in res]
        self.assertEqual(len(set(pws)), 30)
        self.assertFalse(any(set(p) & set("0O1lI") for p in pws))

    def test_existing_student_is_enrolled_without_touching_password(self):
        before = User.objects.get(username="sv3").password
        res = self.run_add("sv3")[0]
        self.assertEqual((res["status"], res["password"]), ("enrolled", ""))
        self.assertEqual(User.objects.get(username="sv3").password, before)
        self.assertTrue(Enrollment.objects.filter(section=self.sec, student=self.s3).exists())

    def test_already_in_class_and_case_insensitive_match(self):
        self.assertEqual(self.run_add("SV1")[0]["status"], "already")
        self.assertEqual(User.objects.filter(username__iexact="sv1").count(), 1)

    def test_student_code_on_profile_matches_existing_account(self):
        p = StudentProfile.objects.get(user=self.s3)
        p.student_code = "B9999999"
        p.save()
        res = self.run_add("b9999999")[0]
        self.assertEqual(res["status"], "enrolled")
        self.assertEqual(User.objects.filter(username__iexact="b9999999").count(), 0)

    def test_non_students_are_never_enrolled_or_modified(self):
        for username in ("gv1", "root"):
            before = User.objects.get(username=username).password
            res = self.run_add(username)[0]
            self.assertEqual(res["status"], "error", username)
            self.assertEqual(User.objects.get(username=username).password, before)
            self.assertFalse(Enrollment.objects.filter(section=self.sec, student__username=username).exists())

    def test_inactive_student_is_skipped(self):
        User.objects.filter(username="sv3").update(is_active=False)
        self.assertEqual(self.run_add("sv3")[0]["status"], "error")

    def test_reset_temp_password_only_before_first_change(self):
        res = self.run_add("B2012345")[0]
        u = User.objects.get(username="B2012345")
        new = S.reset_temp_password(u)
        self.assertTrue(new and new != res["password"])
        self.assertTrue(User.objects.get(username="B2012345").check_password(new))
        StudentProfile.objects.filter(user=u).update(must_change_password=False)  # sinh viên đã tự đổi mật khẩu
        before = User.objects.get(username="B2012345").password
        self.assertIsNone(S.reset_temp_password(User.objects.get(username="B2012345")))
        self.assertEqual(User.objects.get(username="B2012345").password, before)
        self.assertIsNone(S.reset_temp_password(self.s1))  # tài khoản do admin cấp: không đặt lại được


class ChapterTests(World):
    def test_open_close_and_rows(self):
        rows = S.chapter_rows(self.sec)
        self.assertEqual(len(rows), 4)
        self.assertTrue(all(not r["is_open"] for r in rows))
        st = S.set_chapter_open(self.sec, self.ch1, True)
        self.assertIsNotNone(st.opened_at)
        self.assertEqual(S.open_chapter_ids(self.sec), {self.ch1.id})
        first = S.set_chapter_open(self.sec, self.ch1, True).opened_at
        self.assertEqual(first, st.opened_at)  # mở lại không đổi thời điểm mở đầu tiên
        S.set_chapter_open(self.sec, self.ch1, False)
        self.assertEqual(S.open_chapter_ids(self.sec), set())
        self.assertEqual(S.open_chapter_ids(self.sec2), set())  # lớp khác không bị ảnh hưởng


class NumberAndQuestionTests(World):
    def test_parse_number(self):
        for text, want in (("3.5", "3.5"), ("3,5", "3.5"), (" -2 ", "-2"), ("3/4", "0.75"), ("-1/2", "-0.5"), ("1e3", "1E+3")):
            self.assertEqual(S.parse_number(text), Decimal(want), text)
        for bad in ("", "abc", "1/0", "nan", "inf", "1/2/3", "9" * 50, "--1"):
            self.assertIsNone(S.parse_number(bad), bad)

    def test_create_question_validation(self):
        t = self.topic1
        ok = S.create_question(self.gv, t, "mcq", "Q", options=[("a", True), ("b", False)])
        self.assertEqual((ok.status, ok.source, ok.created_by), ("approved", "manual", self.gv))
        self.assertEqual(ok.options.count(), 2)
        bad = [dict(kind="mcq", stem="Q", options=[("a", True)]), dict(kind="mcq", stem="Q", options=[("a", True), ("b", True)]),
               dict(kind="mcq", stem="Q", options=[("a", False), ("b", False)]), dict(kind="mcq", stem="Q", options=[(str(i), i == 0) for i in range(7)]),
               dict(kind="true_false", stem="Q", value="maybe"), dict(kind="numeric", stem="Q", value="abc"), dict(kind="numeric", stem="Q", value="1", tolerance="-1"),
               dict(kind="python", stem="Q"), dict(kind="mcq", stem="  ", options=[("a", True), ("b", False)])]
        for kw in bad:
            with self.assertRaises(ValidationError, msg=kw):
                S.create_question(self.gv, t, **kw)

    def test_true_false_and_numeric_storage(self):
        tf = S.create_question(self.gv, self.topic1, "true_false", "S", value="false")
        self.assertEqual({o.text: o.is_correct for o in tf.options.all()}, {"Đúng": False, "Sai": True})
        nu = S.create_question(self.gv, self.topic1, "numeric", "S", value="0.5", tolerance="0.01")
        self.assertEqual(nu.answer_key, {"value": "0.5", "tolerance": "0.01"})


class AttemptTests(World):
    def test_window_states(self):
        now = timezone.now()
        a, _ = self.make_test(published=False)
        self.assertEqual(S.window_state(a), "draft")
        a.is_published = True
        a.opens_at, a.closes_at = now + timedelta(minutes=5), now + timedelta(hours=1)
        self.assertEqual(S.window_state(a, now), "not_open")
        a.opens_at, a.closes_at = now - timedelta(hours=2), now - timedelta(hours=1)
        self.assertEqual(S.window_state(a, now), "closed")
        a.opens_at = a.closes_at = None
        self.assertEqual(S.window_state(a, now), "open")

    def test_full_marks_and_partial_scores(self):
        a, qs = self.make_test()
        att, why = S.start_or_resume(a, self.s1)
        self.assertEqual(why, "")
        earned, accepted = S.grade_and_submit(att, self.answers(qs))
        att.refresh_from_db()
        self.assertTrue(accepted)
        self.assertEqual((earned, att.score, att.max_score), (Decimal("3"), Decimal("3"), Decimal("3")))
        self.assertEqual(S.to_ten(att.score, att.max_score), Decimal("10.00"))
        att2, _ = S.start_or_resume(*[(self.make_test(attempts=2)[0]), self.s2])
        a2 = att2.assessment
        qs2 = tuple(aq.question for aq in a2.assessmentquestion_set.all())
        S.grade_and_submit(att2, self.answers(qs2, mcq_ok=False, tf_ok=True, num="-2.005"))  # sai 1 câu, số đúng trong sai số
        att2.refresh_from_db()
        self.assertEqual(att2.score, Decimal("2"))
        self.assertEqual(S.to_ten(att2.score, att2.max_score), Decimal("6.67"))

    def test_numeric_tolerance_and_formats(self):
        for text, ok in (("-2", True), ("-2.0", True), ("-4/2", True), ("-2,005", True), ("-2.02", False), ("hai", False), ("", False)):
            a, qs = self.make_test(attempts=1)
            att, _ = S.start_or_resume(a, self.s1)
            S.grade_and_submit(att, {f"q{qs[2].pk}": text})
            ans = StudentAnswer.objects.get(attempt=att, question=qs[2])
            self.assertEqual(ans.is_correct, ok, text)

    def test_tampered_option_ids_score_zero(self):
        a, qs = self.make_test()
        att, _ = S.start_or_resume(a, self.s1)
        other = qs[1].options.get(is_correct=True).pk  # phương án đúng của câu khác
        S.grade_and_submit(att, {f"q{qs[0].pk}": str(other), f"q{qs[1].pk}": "999999", f"q{qs[2].pk}": "x"})
        att.refresh_from_db()
        self.assertEqual(att.score, Decimal("0"))
        S.grade_and_submit(Attempt.objects.get(pk=att.pk), {})  # nộp lặp không làm đổi kết quả
        self.assertEqual(StudentAnswer.objects.filter(attempt=att).count(), 3)

    def test_attempts_limit_resume_and_double_submit(self):
        a, qs = self.make_test(attempts=2)
        first, _ = S.start_or_resume(a, self.s1)
        again, _ = S.start_or_resume(a, self.s1)
        self.assertEqual(first.pk, again.pk)  # tiếp tục lượt đang làm, không tạo thêm
        S.grade_and_submit(first, self.answers(qs))
        self.assertFalse(S.grade_and_submit(first, self.answers(qs))[1])  # nộp lần hai bị bỏ qua
        second, _ = S.start_or_resume(a, self.s1)
        self.assertEqual(second.attempt_no, 2)
        S.grade_and_submit(second, self.answers(qs))
        none, why = S.start_or_resume(a, self.s1)
        self.assertIsNone(none)
        self.assertIn("hết 2 lượt", why)

    def test_not_open_closed_unpublished_and_empty_tests(self):
        now = timezone.now()
        for kwargs, frag in ((dict(published=False), "chưa được xuất bản"), (dict(opens=now + timedelta(hours=1), closes=now + timedelta(hours=2)), "chưa mở"),
                             (dict(opens=now - timedelta(hours=2), closes=now - timedelta(hours=1)), "đã đóng")):
            a, _ = self.make_test(**kwargs)
            att, why = S.start_or_resume(a, self.s1)
            self.assertIsNone(att)
            self.assertIn(frag, why)
        empty, _ = self.make_test()
        empty.assessmentquestion_set.all().delete()
        self.assertIn("chưa có câu hỏi", S.start_or_resume(empty, self.s1)[1])

    def test_time_limit_is_enforced_by_the_server(self):
        a, qs = self.make_test(limit=10)
        att, _ = S.start_or_resume(a, self.s1)
        now = timezone.now()
        self.assertIsNotNone(S.attempt_deadline(att))
        # nộp đúng hạn (còn trong độ trễ cho phép) được nhận
        a2, qs2 = self.make_test(limit=10)
        ok, _ = S.start_or_resume(a2, self.s2)
        earned, accepted = S.grade_and_submit(ok, self.answers(qs2), now=ok.started_at + timedelta(minutes=10, seconds=20))
        self.assertTrue(accepted)
        self.assertEqual(earned, Decimal("3"))
        # nộp quá hạn: câu trả lời không được nhận, điểm 0
        earned, accepted = S.grade_and_submit(att, self.answers(qs), now=att.started_at + timedelta(minutes=10, seconds=45))
        att.refresh_from_db()
        self.assertEqual((accepted, earned, att.score), (False, Decimal("0"), Decimal("0")))
        self.assertEqual(StudentAnswer.objects.filter(attempt=att).count(), 0)

    def test_expired_open_attempt_is_closed_on_return_and_a_new_one_counts_against_limit(self):
        a, qs = self.make_test(limit=5, attempts=2)
        att, _ = S.start_or_resume(a, self.s1)
        Attempt.objects.filter(pk=att.pk).update(started_at=timezone.now() - timedelta(minutes=20))
        new, why = S.start_or_resume(a, self.s1)
        att.refresh_from_db()
        self.assertIsNotNone(att.submitted_at)
        self.assertEqual(att.score, Decimal("0"))
        self.assertEqual((new.attempt_no, why), (2, ""))

    def test_closing_time_caps_the_deadline(self):
        now = timezone.now()
        a, qs = self.make_test(limit=60, closes=now + timedelta(minutes=2))
        att, _ = S.start_or_resume(a, self.s1)
        self.assertLessEqual(S.attempt_deadline(att), now + timedelta(minutes=2, seconds=1))

    def test_answer_visibility_policy(self):
        now = timezone.now()
        for policy, closed, want in (("never", True, False), ("after_submit", False, True), ("after_close", False, False), ("after_close", True, True)):
            a, qs = self.make_test(show=policy, closes=now + timedelta(hours=1))
            att, _ = S.start_or_resume(a, self.s1)
            self.assertFalse(S.answers_visible(a, att), "chưa nộp thì không hiện")
            S.grade_and_submit(att, self.answers(qs))
            att.refresh_from_db()
            at = (a.closes_at + timedelta(minutes=1)) if closed else now
            self.assertEqual(S.answers_visible(a, att, at), want, (policy, closed))
            Attempt.objects.filter(pk=att.pk).delete()


class ResultsTests(World):
    def test_best_attempt_summary_per_question_and_csv(self):
        a, qs = self.make_test(attempts=2)
        att, _ = S.start_or_resume(a, self.s1)
        S.grade_and_submit(att, self.answers(qs, mcq_ok=False, tf_ok=False, num="9"))   # 0/3
        att, _ = S.start_or_resume(a, self.s1)
        S.grade_and_submit(att, self.answers(qs))                                        # 3/3 -> điểm cao nhất
        att, _ = S.start_or_resume(a, self.s2)
        S.grade_and_submit(att, self.answers(qs, mcq_ok=False))                          # 2/3
        res = S.results(a, self.sec)
        rows = {r["student"].username: r for r in res["rows"]}
        self.assertEqual((rows["sv1"]["score"], rows["sv1"]["attempts"]), (Decimal("10.00"), 2))
        self.assertEqual((rows["sv2"]["score"], rows["sv2"]["attempts"]), (Decimal("6.67"), 1))
        sm = res["summary"]
        self.assertEqual((sm["students"], sm["submitted"], sm["not_submitted"]), (2, 2, 0))
        self.assertEqual((sm["mean"], sm["min"], sm["max"], sm["pass_rate"]), (Decimal("8.34"), Decimal("6.67"), Decimal("10.00"), Decimal("100.0")))
        rates = {p["question"].pk: p["rate"] for p in res["per_question"]}
        self.assertEqual(rates[qs[0].pk], Decimal("50.0"))   # câu 1: sv1 đúng (lượt tốt nhất), sv2 sai
        self.assertEqual(rates[qs[1].pk], Decimal("100.0"))
        self.assertIn("sv1", S.results_csv(a, self.sec))

    def test_only_enrolled_students_appear_and_missing_students_are_counted(self):
        a, qs = self.make_test()
        att, _ = S.start_or_resume(a, self.s1)
        S.grade_and_submit(att, self.answers(qs))
        res = S.results(a, self.sec)
        self.assertEqual({r["student"].username for r in res["rows"]}, {"sv1", "sv2"})
        self.assertEqual(res["summary"]["not_submitted"], 1)
        self.assertEqual(S.results(a, self.sec2)["summary"]["submitted"], 0)  # lớp khác có sv3 chưa làm

    def test_csv_blocks_formula_injection(self):
        for v, want in (("=1+1", "'=1+1"), ("+cmd", "'+cmd"), ("-1", "'-1"), ("@SUM(A1)", "'@SUM(A1)"), ("\tx", "'\tx"), ("An", "An"), (None, ""), (5, "5")):
            self.assertEqual(S.csv_safe(v), want)
        evil = User.objects.create_user("=HYPERLINK(1)", password="x-test-pass", role="student", first_name="=cmd|' /C calc'!A0")
        Enrollment.objects.create(section=self.sec, student=evil)
        a, _ = self.make_test()
        out = S.results_csv(a, self.sec)
        self.assertIn("'=HYPERLINK(1)", out)
        self.assertNotIn("\n=HYPERLINK", out)
        self.assertIn("'=cmd", out)
