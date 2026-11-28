import re

from django import forms

from assessment.models import Assessment, Question
from courses.models import ClassSection, Course, Semester, Topic

CODE_RE = re.compile(r"^[A-Za-z0-9._ -]{2,30}$")
DT = {"type": "datetime-local"}
DT_FORMATS = ["%Y-%m-%dT%H:%M", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M"]


class ClassForm(forms.Form):
    code = forms.CharField(label="Mã lớp", max_length=30)
    semester = forms.ModelChoiceField(label="Học kỳ", queryset=Semester.objects.none())
    course = forms.ModelChoiceField(label="Học phần", queryset=Course.objects.none())

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.fields["semester"].queryset = Semester.objects.order_by("-id")
        self.fields["course"].queryset = Course.objects.order_by("code")

    def clean_code(self):
        c = self.cleaned_data["code"].strip()
        if not CODE_RE.match(c):
            raise forms.ValidationError("Mã lớp gồm chữ, số, dấu cách . _ - và dài 2–30 ký tự.")
        return c

    def clean(self):
        d = super().clean()
        if d.get("code") and d.get("semester") and d.get("course") and ClassSection.objects.filter(course=d["course"], semester=d["semester"], code__iexact=d["code"]).exists():
            raise forms.ValidationError("Đã có lớp cùng mã trong học kỳ này.")
        return d


class AssessmentForm(forms.ModelForm):
    opens_at = forms.DateTimeField(label="Mở lúc", required=False, input_formats=DT_FORMATS, widget=forms.DateTimeInput(attrs=DT, format="%Y-%m-%dT%H:%M"))
    closes_at = forms.DateTimeField(label="Đóng lúc", required=False, input_formats=DT_FORMATS, widget=forms.DateTimeInput(attrs=DT, format="%Y-%m-%dT%H:%M"))
    time_limit_min = forms.IntegerField(label="Thời gian làm bài (phút)", required=False, min_value=1, max_value=300)
    max_attempts = forms.IntegerField(label="Số lượt làm tối đa", min_value=1, max_value=10, initial=1)

    class Meta:
        model = Assessment
        fields = ["chapter", "title", "opens_at", "closes_at", "time_limit_min", "max_attempts", "show_answers"]
        labels = {"chapter": "Chương", "title": "Tên bài kiểm tra", "show_answers": "Hiện đáp án"}

    def __init__(self, section, *a, **kw):
        super().__init__(*a, **kw)
        self.fields["chapter"].queryset = section.course.chapters.order_by("order")
        self.fields["chapter"].required = True
        self.fields["chapter"].empty_label = "— chọn chương —"
        self.fields["title"].max_length = 200

    def clean(self):
        d = super().clean()
        if d.get("opens_at") and d.get("closes_at") and d["closes_at"] <= d["opens_at"]:
            raise forms.ValidationError("Thời điểm đóng phải sau thời điểm mở.")
        return d


class QuestionForm(forms.Form):
    topic = forms.ModelChoiceField(label="Mục kiến thức", queryset=Topic.objects.none())
    kind = forms.ChoiceField(label="Loại câu hỏi", choices=[("mcq", "Trắc nghiệm (một đáp án đúng)"), ("true_false", "Đúng / Sai"), ("numeric", "Đáp án là một số")])
    stem = forms.CharField(label="Nội dung câu hỏi", widget=forms.Textarea(attrs={"rows": 3}), max_length=4000)
    explanation = forms.CharField(label="Giải thích (hiện cho sinh viên theo chính sách xem đáp án)", required=False, widget=forms.Textarea(attrs={"rows": 2}), max_length=4000)
    opt1 = forms.CharField(required=False, max_length=500)
    opt2 = forms.CharField(required=False, max_length=500)
    opt3 = forms.CharField(required=False, max_length=500)
    opt4 = forms.CharField(required=False, max_length=500)
    opt5 = forms.CharField(required=False, max_length=500)
    opt6 = forms.CharField(required=False, max_length=500)
    correct = forms.ChoiceField(required=False, choices=[(str(i), str(i)) for i in range(1, 7)])
    tf_value = forms.ChoiceField(required=False, choices=[("true", "Đúng"), ("false", "Sai")])
    value = forms.CharField(required=False, max_length=40)
    tolerance = forms.CharField(required=False, max_length=40, initial="0")

    def __init__(self, chapter, *a, **kw):
        super().__init__(*a, **kw)
        self.fields["topic"].queryset = Topic.objects.filter(chapter=chapter).order_by("order")
        self.fields["topic"].empty_label = None  # mặc định mục kiến thức đầu tiên của chương

    def options(self):
        d = self.cleaned_data
        return [(d.get(f"opt{i}", ""), d.get("correct") == str(i)) for i in range(1, 7) if d.get(f"opt{i}", "").strip()]
