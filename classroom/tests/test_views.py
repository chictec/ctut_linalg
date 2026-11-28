"""Giao diện lớp học: phân quyền theo từng đối tượng, luồng của giảng viên và sinh viên, bảo mật."""
import json
from datetime import timedelta

from django.test import Client
from django.urls import reverse
from django.utils import timezone

from accounts.models import StudentProfile, User
from assessment.models import Assessment, AssessmentQuestion, Attempt, Question
from classroom import services as S
from courses.models import ClassSection, Enrollment, SectionChapter

from .base import World


def url(name, *args):
    return reverse(f"classroom:{name}", args=args)


class Perm(World):
    def lecturer_urls(self, a):
        s = self.sec.pk
        return [("get", url("test_create", s)), ("get", url("test_manage", s, a.pk)), ("get", url("test_results", s, a.pk)), ("get", url("test_results_csv", s, a.pk)),
                ("post", url("add_students", s)), ("post", url("remove_student", s, 1)), ("post", url("reset_password", s, 1)),
                ("post", url("toggle_chapter", s, self.ch1.pk)), ("post", url("question_add", s, a.pk)), ("post", url("question_pick", s, a.pk)),
                ("post", url("question_remove", s, a.pk, 1)), ("post", url("test_publish", s, a.pk)), ("post", url("test_delete", s, a.pk)), ("post", url("create"))]

    def call(self, c, method, u, **data):
        return getattr(c, method)(u, data)


class PermissionMatrixTests(Perm):
    def test_anonymous_is_redirected_to_login_everywhere(self):
        a, _ = self.make_test()
        for method, u in self.lecturer_urls(a) + [("get", url("index")), ("get", url("detail", self.sec.pk)), ("get", url("take", self.sec.pk, a.pk)),
                                                    ("get", url("attempt", self.sec.pk, a.pk))]:
            r = self.call(self.client, method, u)
            self.assertEqual(r.status_code, 302, u)
            self.assertIn("/tai-khoan/login/", r["Location"], u)

    def test_student_cannot_use_any_lecturer_endpoint(self):
        a, _ = self.make_test()
        self.client.force_login(self.s1)
        for method, u in self.lecturer_urls(a):
            self.assertEqual(self.call(self.client, method, u).status_code, 403, u)

    def test_other_lecturer_gets_404_not_403_for_foreign_class(self):
        a, _ = self.make_test()
        self.client.force_login(self.gv2)
        for method, u in self.lecturer_urls(a):
            if u == url("create"):
                continue
            self.assertEqual(self.call(self.client, method, u).status_code, 404, u)
        self.assertEqual(self.client.get(url("detail", self.sec.pk)).status_code, 404)

    def test_owner_and_admin_can_open_pages(self):
        a, _ = self.make_test()
        for user in (self.gv, self.admin):
            self.client.force_login(user)
            for u in (url("index"), url("detail", self.sec.pk), url("detail", self.sec.pk) + "?tab=chuong", url("detail", self.sec.pk) + "?tab=kiem-tra",
                      url("test_create", self.sec.pk), url("test_manage", self.sec.pk, a.pk), url("test_results", self.sec.pk, a.pk), url("test_results_csv", self.sec.pk, a.pk)):
                self.assertEqual(self.client.get(u).status_code, 200, (user.username, u))

    def test_student_sees_only_enrolled_classes(self):
        self.client.force_login(self.s1)
        self.assertEqual(self.client.get(url("detail", self.sec.pk)).status_code, 200)
        self.assertEqual(self.client.get(url("detail", self.sec2.pk)).status_code, 404)
        html = self.client.get(url("index")).content.decode()
        self.assertIn("DH26-A", html)
        self.assertNotIn("DH26-B", html)

    def test_lecturer_index_lists_only_own_classes(self):
        self.client.force_login(self.gv)
        html = self.client.get(url("index")).content.decode()
        self.assertIn("DH26-A", html)
        self.assertNotIn("DH26-B", html)

    def test_post_endpoints_reject_get(self):
        self.client.force_login(self.gv)
        a, _ = self.make_test()
        for u in (url("create"), url("add_students", self.sec.pk), url("toggle_chapter", self.sec.pk, self.ch1.pk), url("test_publish", self.sec.pk, a.pk), url("test_delete", self.sec.pk, a.pk)):
            self.assertEqual(self.client.get(u).status_code, 405, u)

    def test_csrf_is_enforced_on_state_changes(self):
        c = Client(enforce_csrf_checks=True)
        c.force_login(self.gv)
        for u, data in ((url("create"), {"code": "X1", "semester": self.sem.pk, "course": self.course.pk}), (url("add_students", self.sec.pk), {"students": "AB123"}),
                        (url("toggle_chapter", self.sec.pk, self.ch1.pk), {"action": "open"})):
            self.assertEqual(c.post(u, data).status_code, 403, u)
        self.assertFalse(User.objects.filter(username="AB123").exists())
        self.assertEqual(S.open_chapter_ids(self.sec), set())


class ClassAndRosterTests(Perm):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.gv)

    def test_create_class(self):
        r = self.client.post(url("create"), {"code": "DH26-C", "semester": self.sem.pk, "course": self.course.pk})
        sec = ClassSection.objects.get(code="DH26-C")
        self.assertRedirects(r, url("detail", sec.pk))
        self.assertEqual((sec.lecturer, sec.course, sec.semester), (self.gv, self.course, self.sem))

    def test_create_class_validation(self):
        for data, frag in (({"code": "DH26-A", "semester": self.sem.pk, "course": self.course.pk}, "Đã có lớp"), ({"code": "<b>", "semester": self.sem.pk, "course": self.course.pk}, "Mã lớp"),
                           ({"code": "OK1", "semester": 999999, "course": self.course.pk}, "")):
            before = ClassSection.objects.count()
            r = self.client.post(url("create"), data, follow=True)
            self.assertEqual(ClassSection.objects.count(), before, data)
            if frag:
                self.assertContains(r, frag)

    def test_cannot_create_class_for_someone_else(self):
        self.client.post(url("create"), {"code": "Z1", "semester": self.sem.pk, "course": self.course.pk, "lecturer": self.gv2.pk})
        self.assertEqual(ClassSection.objects.get(code="Z1").lecturer, self.gv)

    def test_add_students_shows_credentials_once_with_no_store(self):
        r = self.client.post(url("add_students", self.sec.pk), {"students": "B2012345, Nguyễn Văn An\nB2012346, Trần Thị Bình\nbad code!"})
        self.assertEqual(r.status_code, 200)
        self.assertIn("no-store", r["Cache-Control"])
        html = r.content.decode()
        shown = __import__("re").findall(r"<code>([^<]+)</code>", html)  # mật khẩu tạm hiển thị trong bảng
        self.assertEqual(len(shown), 2)
        self.assertTrue(User.objects.get(username="B2012345").check_password(shown[0]))
        self.assertIn("Dòng không hợp lệ", html)
        self.assertEqual(Enrollment.objects.filter(section=self.sec).count(), 4)
        again = self.client.get(url("detail", self.sec.pk)).content.decode()  # trang danh sách không chứa mật khẩu tạm
        self.assertFalse(any(p in again for p in shown))
        self.assertIn("Chưa đổi mật khẩu tạm", again)

    def test_bad_lists_are_rejected_with_message(self):
        for text in ("", "\n".join(f"SV{i:05d}" for i in range(201))):
            r = self.client.post(url("add_students", self.sec.pk), {"students": text}, follow=True)
            self.assertEqual(r.status_code, 200)
            self.assertEqual(Enrollment.objects.filter(section=self.sec).count(), 2)

    def test_html_in_names_is_escaped_everywhere(self):
        evil = "<script>alert(1)</script>"
        r = self.client.post(url("add_students", self.sec.pk), {"students": f"XSS001, {evil}"})
        self.assertNotIn(evil, r.content.decode())
        self.assertIn("&lt;script&gt;", r.content.decode())
        self.assertNotIn(evil, self.client.get(url("detail", self.sec.pk)).content.decode())

    def test_remove_student_keeps_account_and_scoped_to_class(self):
        e = Enrollment.objects.get(section=self.sec, student=self.s1)
        e3 = Enrollment.objects.get(section=self.sec2, student=self.s3)
        self.assertEqual(self.client.post(url("remove_student", self.sec.pk, e3.pk)).status_code, 404)  # lớp khác
        self.assertTrue(Enrollment.objects.filter(pk=e3.pk).exists())
        self.client.post(url("remove_student", self.sec.pk, e.pk))
        self.assertFalse(Enrollment.objects.filter(pk=e.pk).exists())
        self.assertTrue(User.objects.filter(pk=self.s1.pk).exists())

    def test_reset_password_only_for_unchanged_temp_accounts(self):
        self.client.post(url("add_students", self.sec.pk), {"students": "TMP0001"})
        u = User.objects.get(username="TMP0001")
        e = Enrollment.objects.get(section=self.sec, student=u)
        before = u.password
        r = self.client.post(url("reset_password", self.sec.pk, e.pk))
        self.assertEqual(r.status_code, 200)
        self.assertIn("no-store", r["Cache-Control"])
        self.assertNotEqual(User.objects.get(pk=u.pk).password, before)
        e1 = Enrollment.objects.get(section=self.sec, student=self.s1)  # tài khoản do admin cấp
        keep = User.objects.get(pk=self.s1.pk).password
        r = self.client.post(url("reset_password", self.sec.pk, e1.pk), follow=True)
        self.assertContains(r, "Chỉ đặt lại được")
        self.assertEqual(User.objects.get(pk=self.s1.pk).password, keep)

    def test_roster_actions_cannot_touch_other_classes_enrollments(self):
        e3 = Enrollment.objects.get(section=self.sec2, student=self.s3)
        self.assertEqual(self.client.post(url("reset_password", self.sec.pk, e3.pk)).status_code, 404)


class ChapterAndStudentViewTests(Perm):
    def test_open_close_changes_what_students_see(self):
        a, _ = self.make_test()
        self.client.force_login(self.s1)
        html = self.client.get(url("detail", self.sec.pk)).content.decode()
        self.assertIn("Giảng viên chưa mở", html)
        self.assertNotIn("Giải toán từng bước", html.split("<h1>")[1])  # chưa mở: không có liên kết công cụ học
        self.assertNotIn(a.title, html)
        self.assertEqual(self.client.get(url("take", self.sec.pk, a.pk)).status_code, 404)
        self.client.force_login(self.gv)
        self.client.post(url("toggle_chapter", self.sec.pk, self.ch1.pk), {"action": "open"})
        self.client.force_login(self.s1)
        html = self.client.get(url("detail", self.sec.pk)).content.decode()
        self.assertIn(a.title, html)
        self.assertEqual(self.client.get(url("take", self.sec.pk, a.pk)).status_code, 200)
        self.client.force_login(self.gv)
        self.client.post(url("toggle_chapter", self.sec.pk, self.ch1.pk), {"action": "close"})
        self.client.force_login(self.s1)
        self.assertEqual(self.client.get(url("take", self.sec.pk, a.pk)).status_code, 404)

    def test_toggle_validates_chapter_and_action(self):
        self.client.force_login(self.gv)
        self.assertEqual(self.client.post(url("toggle_chapter", self.sec.pk, self.ch1.pk), {"action": "explode"}).status_code, 403)
        self.assertEqual(self.client.post(url("toggle_chapter", self.sec.pk, 999999), {"action": "open"}).status_code, 404)
        self.assertFalse(SectionChapter.objects.filter(section=self.sec, is_open=True).exists())

    def test_open_state_is_per_class(self):
        self.client.force_login(self.gv)
        self.client.post(url("toggle_chapter", self.sec.pk, self.ch2.pk), {"action": "open"})
        self.assertEqual(S.open_chapter_ids(self.sec2), set())

    def test_student_index_lists_pending_tests_only_for_open_chapters(self):
        a, _ = self.make_test()
        self.client.force_login(self.s1)
        self.assertNotIn(a.title, self.client.get(url("index")).content.decode())
        S.set_chapter_open(self.sec, self.ch1, True)
        self.assertIn(a.title, self.client.get(url("index")).content.decode())


class TestAuthoringTests(Perm):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.gv)

    def create(self, **over):
        now = timezone.now()
        data = {"chapter": self.ch1.pk, "title": "KT chương 1", "opens_at": (now - timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M"),
                "closes_at": (now + timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M"), "time_limit_min": 20, "max_attempts": 2, "show_answers": "after_submit"}
        data.update(over)
        return self.client.post(url("test_create", self.sec.pk), data)

    def test_create_test_starts_as_draft_and_belongs_to_the_class(self):
        r = self.create()
        a = Assessment.objects.get(title="KT chương 1")
        self.assertRedirects(r, url("test_manage", self.sec.pk, a.pk))
        self.assertEqual((a.section, a.chapter, a.is_published, a.created_by, a.max_attempts, a.time_limit_min), (self.sec, self.ch1, False, self.gv, 2, 20))

    def test_create_validation(self):
        now = timezone.now()
        bad = [dict(closes_at=(now - timedelta(days=1)).strftime("%Y-%m-%dT%H:%M")), dict(max_attempts=0), dict(max_attempts=99), dict(time_limit_min=0), dict(time_limit_min=999),
               dict(title=""), dict(chapter=999999), dict(show_answers="hack")]
        for over in bad:
            self.assertEqual(self.create(**over).status_code, 200, over)
        self.assertEqual(Assessment.objects.count(), 0)

    def test_chapter_from_another_course_is_not_accepted(self):
        from courses.models import Chapter, Course
        other = Course.objects.create(code="XX001", name="Môn khác")
        foreign = Chapter.objects.create(course=other, order=1, title="Chương lạ")
        self.assertEqual(self.create(chapter=foreign.pk).status_code, 200)
        self.assertEqual(Assessment.objects.count(), 0)

    def new_test(self):
        self.create()
        return Assessment.objects.get(title="KT chương 1")

    def test_add_all_three_question_kinds_and_publish(self):
        a = self.new_test()
        add = lambda **d: self.client.post(url("question_add", self.sec.pk, a.pk), {"topic": self.topic1.pk, "stem": "Câu hỏi", **d})  # noqa: E731
        add(kind="mcq", opt1="A", opt2="B", opt3="C", correct="2")
        add(kind="true_false", tf_value="false")
        add(kind="numeric", value="1/2", tolerance="0.001")
        self.assertEqual(a.assessmentquestion_set.count(), 3)
        mcq = a.assessmentquestion_set.get(order=0).question
        self.assertEqual([o.is_correct for o in mcq.options.all()], [False, True, False])
        self.assertEqual(a.assessmentquestion_set.get(order=2).question.answer_key, {"value": "0.5", "tolerance": "0.001"})
        self.client.post(url("test_publish", self.sec.pk, a.pk), {"action": "publish"})
        a.refresh_from_db()
        self.assertTrue(a.is_published)

    def test_invalid_questions_are_not_added(self):
        a = self.new_test()
        add = lambda **d: self.client.post(url("question_add", self.sec.pk, a.pk), {"topic": self.topic1.pk, "stem": "Q", **d}, follow=True)  # noqa: E731
        add(kind="mcq", opt1="A", correct="1")                       # một phương án
        add(kind="mcq", opt1="A", opt2="B", correct="")              # không có đáp án đúng
        add(kind="numeric", value="abc")
        add(kind="essay")
        add(kind="mcq", opt1="A", opt2="B", correct="1", topic=999999)
        self.assertEqual(a.assessmentquestion_set.count(), 0)

    def test_topic_must_belong_to_the_tests_chapter(self):
        from courses.models import Topic
        a = self.new_test()
        foreign = Topic.objects.filter(chapter=self.ch2).first()
        self.client.post(url("question_add", self.sec.pk, a.pk), {"topic": foreign.pk, "stem": "Q", "kind": "true_false", "tf_value": "true"})
        self.assertEqual(a.assessmentquestion_set.count(), 0)

    def test_cannot_publish_empty_test(self):
        a = self.new_test()
        self.client.post(url("test_publish", self.sec.pk, a.pk), {"action": "publish"})
        a.refresh_from_db()
        self.assertFalse(a.is_published)

    def test_bank_picking_is_limited_to_same_chapter_approved_gradable(self):
        from courses.models import Topic
        a = self.new_test()
        good = S.create_question(self.gv, self.topic1, "true_false", "Trong ngân hàng", value="true")
        t2 = Topic.objects.filter(chapter=self.ch2).first()
        other_chapter = S.create_question(self.gv, t2, "true_false", "Chương khác", value="true")
        draft = S.create_question(self.gv, self.topic1, "true_false", "Nháp", value="true")
        Question.objects.filter(pk=draft.pk).update(status=Question.Status.DRAFT)
        essay = Question.objects.create(topic=self.topic1, kind="short_text", stem="Tự luận", status=Question.Status.APPROVED, created_by=self.gv)
        self.client.post(url("question_pick", self.sec.pk, a.pk), {"q": [good.pk, other_chapter.pk, draft.pk, essay.pk, "abc", "999999"]})
        self.assertEqual([aq.question_id for aq in a.assessmentquestion_set.all()], [good.pk])
        page = self.client.get(url("test_manage", self.sec.pk, a.pk)).content.decode()
        self.assertNotIn("Chương khác", page)

    def test_remove_question_renumbers(self):
        a, qs = self.make_test(published=False)
        aq = a.assessmentquestion_set.get(order=0)
        self.client.post(url("question_remove", self.sec.pk, a.pk, aq.pk))
        self.assertEqual(list(a.assessmentquestion_set.order_by("order").values_list("order", flat=True)), [0, 1])

    def test_content_is_locked_once_students_have_attempted(self):
        a, qs = self.make_test()
        att, _ = S.start_or_resume(a, self.s1)
        S.grade_and_submit(att, self.answers(qs))
        aq = a.assessmentquestion_set.first()
        self.client.post(url("question_remove", self.sec.pk, a.pk, aq.pk))
        self.client.post(url("question_add", self.sec.pk, a.pk), {"topic": self.topic1.pk, "stem": "Thêm", "kind": "true_false", "tf_value": "true"})
        self.assertEqual(a.assessmentquestion_set.count(), 3)
        r = self.client.post(url("test_delete", self.sec.pk, a.pk), follow=True)
        self.assertTrue(Assessment.objects.filter(pk=a.pk).exists())
        self.assertContains(r, "không xóa được")

    def test_delete_unused_test(self):
        a = self.new_test()
        self.client.post(url("test_delete", self.sec.pk, a.pk))
        self.assertFalse(Assessment.objects.filter(pk=a.pk).exists())

    def test_assessment_of_another_class_is_unreachable_through_my_class_url(self):
        other, _ = self.make_test(section=self.sec2)
        for name in ("test_manage", "test_results", "test_results_csv"):
            self.assertEqual(self.client.get(url(name, self.sec.pk, other.pk)).status_code, 404, name)
        self.assertEqual(self.client.post(url("test_publish", self.sec.pk, other.pk), {"action": "publish"}).status_code, 404)

    def test_stem_html_is_escaped_on_manage_page(self):
        a = self.new_test()
        self.client.post(url("question_add", self.sec.pk, a.pk), {"topic": self.topic1.pk, "stem": "<img src=x onerror=alert(1)>", "kind": "true_false", "tf_value": "true"})
        page = self.client.get(url("test_manage", self.sec.pk, a.pk)).content.decode()
        self.assertNotIn("<img src=x", page)
        self.assertIn("&lt;img src=x", page)


class TakingTests(Perm):
    def setUp(self):
        super().setUp()
        S.set_chapter_open(self.sec, self.ch1, True)
        self.a, self.qs = self.make_test(attempts=2, limit=15)
        self.client.force_login(self.s1)

    def start(self):
        return self.client.post(url("take", self.sec.pk, self.a.pk))

    def test_questions_page_never_reveals_answers(self):
        self.start()
        html = self.client.get(url("attempt", self.sec.pk, self.a.pk)).content.decode()
        self.assertIn("2 + 2 = ?", html)
        for leak in ("is_correct", "answer_key", "badge ok\">đúng", "tolerance", '"value": "-2"'):
            self.assertNotIn(leak, html)
        self.assertEqual(html.count('type="radio"'), 5)  # 3 + 2 phương án, không đánh dấu phương án đúng
        self.assertFalse(__import__("re").search(r"<input[^>]*type=\"radio\"[^>]*checked", html))
        self.assertIn("no-store", self.client.get(url("attempt", self.sec.pk, self.a.pk))["Cache-Control"])

    def test_full_flow_and_result_page(self):
        self.start()
        r = self.client.post(url("attempt", self.sec.pk, self.a.pk), self.answers(self.qs))
        att = Attempt.objects.get(assessment=self.a, student=self.s1)
        self.assertRedirects(r, url("attempt_result", self.sec.pk, self.a.pk, att.pk))
        page = self.client.get(url("attempt_result", self.sec.pk, self.a.pk, att.pk)).content.decode()
        self.assertIn("10,00", page)  # số hiển thị theo định dạng Việt Nam
        self.assertIn("Chính sách xem đáp án", page)  # after_close và bài chưa đóng: chưa hiện đáp án chi tiết
        self.assertNotIn("Đáp án đúng", page)

    def test_answers_shown_after_submit_policy(self):
        Assessment.objects.filter(pk=self.a.pk).update(show_answers="after_submit")
        self.start()
        self.client.post(url("attempt", self.sec.pk, self.a.pk), self.answers(self.qs, mcq_ok=False, num="9"))
        att = Attempt.objects.get(assessment=self.a, student=self.s1)
        page = self.client.get(url("attempt_result", self.sec.pk, self.a.pk, att.pk)).content.decode()
        self.assertIn("Đáp án đúng: 4", page)
        self.assertIn("Đáp án đúng: -2", page)

    def test_attempt_result_belongs_to_the_student(self):
        self.start()
        self.client.post(url("attempt", self.sec.pk, self.a.pk), self.answers(self.qs))
        att = Attempt.objects.get(assessment=self.a, student=self.s1)
        self.client.force_login(self.s2)  # bạn cùng lớp
        self.assertEqual(self.client.get(url("attempt_result", self.sec.pk, self.a.pk, att.pk)).status_code, 404)
        self.client.force_login(self.s3)  # lớp khác
        self.assertEqual(self.client.get(url("attempt_result", self.sec.pk, self.a.pk, att.pk)).status_code, 404)
        self.client.force_login(self.gv)  # giảng viên xem qua trang kết quả của mình, không qua trang của sinh viên
        self.assertEqual(self.client.get(url("attempt_result", self.sec.pk, self.a.pk, att.pk)).status_code, 404)

    def test_other_class_student_cannot_take(self):
        self.client.force_login(self.s3)
        self.assertEqual(self.client.get(url("take", self.sec.pk, self.a.pk)).status_code, 404)
        self.assertEqual(self.client.post(url("take", self.sec.pk, self.a.pk)).status_code, 404)

    def test_unpublished_or_closed_chapter_tests_are_hidden(self):
        Assessment.objects.filter(pk=self.a.pk).update(is_published=False)
        self.assertEqual(self.client.get(url("take", self.sec.pk, self.a.pk)).status_code, 404)

    def test_attempt_limit_and_window_messages(self):
        for _ in range(2):
            self.start()
            self.client.post(url("attempt", self.sec.pk, self.a.pk), self.answers(self.qs))
        r = self.client.post(url("take", self.sec.pk, self.a.pk), follow=True)
        self.assertContains(r, "hết 2 lượt")
        self.assertEqual(Attempt.objects.filter(assessment=self.a, student=self.s1).count(), 2)

    def test_late_submission_is_discarded(self):
        self.start()
        att = Attempt.objects.get(assessment=self.a, student=self.s1)
        Attempt.objects.filter(pk=att.pk).update(started_at=timezone.now() - timedelta(minutes=16))
        r = self.client.post(url("attempt", self.sec.pk, self.a.pk), self.answers(self.qs), follow=True)
        att.refresh_from_db()
        self.assertEqual(att.score, 0)
        self.assertContains(r, "Hết thời gian")
        self.assertFalse(att.answers.exists() if hasattr(att, "answers") else att.studentanswer_set.exists())

    def test_attempt_page_without_open_attempt_redirects(self):
        r = self.client.get(url("attempt", self.sec.pk, self.a.pk))
        self.assertRedirects(r, url("take", self.sec.pk, self.a.pk))

    def test_questions_page_escapes_html(self):
        evil = S.create_question(self.gv, self.topic1, "true_false", "<script>alert('x')</script>", value="true")
        AssessmentQuestion.objects.create(assessment=self.a, question=evil, order=9, points=1)
        self.start()
        html = self.client.get(url("attempt", self.sec.pk, self.a.pk)).content.decode()
        self.assertNotIn("<script>alert('x')", html)
        self.assertIn("&lt;script&gt;", html)


class ResultsViewTests(Perm):
    def test_results_and_csv_for_the_owner(self):
        S.set_chapter_open(self.sec, self.ch1, True)
        a, qs = self.make_test()
        att, _ = S.start_or_resume(a, self.s1)
        S.grade_and_submit(att, self.answers(qs))
        self.client.force_login(self.gv)
        page = self.client.get(url("test_results", self.sec.pk, a.pk)).content.decode()
        self.assertIn("1/2", page)
        self.assertIn("10,00", page)
        r = self.client.get(url("test_results_csv", self.sec.pk, a.pk))
        self.assertEqual(r["Content-Type"], "text/csv; charset=utf-8")
        self.assertIn("attachment", r["Content-Disposition"])
        body = r.content.decode("utf-8")
        self.assertTrue(body.startswith("\ufeff"))
        self.assertIn("sv1", body)
        self.assertNotIn("sv3", body)  # sinh viên lớp khác không có trong kết quả

    def test_other_lecturer_cannot_download(self):
        a, _ = self.make_test()
        self.client.force_login(self.gv2)
        self.assertEqual(self.client.get(url("test_results_csv", self.sec.pk, a.pk)).status_code, 404)


class TempPasswordFlowTests(Perm):
    def setUp(self):
        super().setUp()
        rows, _ = S.parse_student_list("NEW0001, Sinh Viên Mới")
        self.pw = S.add_students(self.sec, rows)[0]["password"]
        self.login = lambda pw=None: self.client.post("/tai-khoan/login/", {"username": "NEW0001", "password": pw or self.pw, "role": "student"})

    def test_first_login_forces_password_change_everywhere(self):
        self.assertEqual(self.login().status_code, 302)
        for path in ("/", "/truc-quan/", "/lop-hoc/", "/tai-khoan/dashboard/"):
            r = self.client.get(path)
            self.assertEqual(r.status_code, 302, path)
            self.assertEqual(r["Location"], "/tai-khoan/doi-mat-khau/", path)
        r = self.client.post("/api/solve/", json.dumps({"type": "rank", "matrix": "1 2\n3 4"}), content_type="application/json")
        self.assertEqual(r.status_code, 403)
        self.assertFalse(r.json()["ok"])
        self.assertEqual(self.client.get("/tai-khoan/doi-mat-khau/").status_code, 200)
        self.assertEqual(self.client.get("/healthz").status_code, 200)

    def test_change_password_clears_the_flag_and_unlocks_the_site(self):
        self.login()
        r = self.client.post("/tai-khoan/doi-mat-khau/", {"old_password": self.pw, "new_password1": "Mat-khau-moi-9x!", "new_password2": "Mat-khau-moi-9x!"})
        self.assertEqual(r.status_code, 302)
        self.assertFalse(StudentProfile.objects.get(user__username="NEW0001").must_change_password)
        self.assertEqual(self.client.get("/lop-hoc/").status_code, 200)
        self.client.logout()
        self.assertEqual(self.login("Mat-khau-moi-9x!").status_code, 302)
        self.assertEqual(self.client.get("/lop-hoc/").status_code, 200)  # đăng nhập lại: không bị buộc đổi nữa
        self.client.logout()
        self.assertEqual(self.login(self.pw).status_code, 200)  # mật khẩu tạm cũ không còn dùng được

    def test_new_password_must_differ_and_be_strong(self):
        self.login()
        # "new0001x" quá giống tên đăng nhập NEW0001
        for new, frag in ((self.pw, "khác mật khẩu hiện tại"), ("12345678", ""), ("abc", ""), ("new0001x", "")):
            r = self.client.post("/tai-khoan/doi-mat-khau/", {"old_password": self.pw, "new_password1": new, "new_password2": new})
            self.assertEqual(r.status_code, 200, new)
            if frag:
                self.assertContains(r, frag)
        self.assertTrue(StudentProfile.objects.get(user__username="NEW0001").must_change_password)
        r = self.client.post("/tai-khoan/doi-mat-khau/", {"old_password": "sai-mat-khau", "new_password1": "Mat-khau-moi-9x!", "new_password2": "Mat-khau-moi-9x!"})
        self.assertEqual(r.status_code, 200)

    def test_logout_is_allowed_while_flag_is_on(self):
        self.login()
        self.assertEqual(self.client.post("/tai-khoan/logout/").status_code, 302)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_admin_created_students_are_never_forced(self):
        self.client.post("/tai-khoan/login/", {"username": "sv1", "password": "x-test-pass", "role": "student"})
        self.assertEqual(self.client.get("/lop-hoc/").status_code, 200)

    def test_topbar_links_to_classroom(self):
        self.client.force_login(self.s1)
        self.assertIn("/lop-hoc/", self.client.get("/").content.decode())
