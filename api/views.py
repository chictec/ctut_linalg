from rest_framework import serializers
from rest_framework.generics import ListAPIView
from rest_framework.response import Response
from rest_framework.views import APIView

from courses.models import Topic
from solver.models import Solution, SolutionStep, SolutionVerification
from solver.viz_link import suggest_visualization
from rest_framework.generics import ListAPIView, RetrieveUpdateAPIView


class MeView(APIView):
    def get(self, request):
        u = request.user
        return Response({"username": u.username, "full_name": u.get_full_name(), "role": u.role, "can_research": u.can_research})


class TopicSerializer(serializers.ModelSerializer):
    number = serializers.CharField(read_only=True)
    chapter = serializers.IntegerField(source="chapter.order", read_only=True)

    class Meta:
        model = Topic
        fields = ("id", "number", "chapter", "title")


class TopicList(ListAPIView):
    queryset = Topic.objects.select_related("chapter").all()
    serializer_class = TopicSerializer
    pagination_class = None


class StepSerializer(serializers.ModelSerializer):
    class Meta:
        model = SolutionStep
        fields = ("order", "title", "operation_latex", "expr_before", "expr_after", "explanation", "latex",
                  "verification_status", "generated_by")


class VerificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = SolutionVerification
        fields = ("check_name", "passed", "detail")


class SolutionListSerializer(serializers.ModelSerializer):
    problem_type = serializers.CharField(source="problem.problem_type.code", read_only=True)
    problem_type_name = serializers.CharField(source="problem.problem_type.name", read_only=True)
    topic = serializers.CharField(source="problem.topic.number", read_only=True, default=None)

    class Meta:
        model = Solution
        fields = ("id", "problem_type", "problem_type_name", "topic", "method", "answer_text", "verified",
                  "n_steps", "is_saved", "note", "created_at")
        read_only_fields = fields


class SolutionDetailSerializer(SolutionListSerializer):
    input_data = serializers.JSONField(source="problem.input_data", read_only=True)
    steps = StepSerializer(many=True, read_only=True)
    verifications = VerificationSerializer(many=True, read_only=True)
    viz = serializers.SerializerMethodField()

    def get_viz(self, obj):
        """Gợi ý mẫu trực quan hóa (Module 2) từ đề bài đã lưu."""
        return suggest_visualization(obj.problem.problem_type.code, obj.problem.input_data or {})

    class Meta(SolutionListSerializer.Meta):
        fields = SolutionListSerializer.Meta.fields + ("problem_latex", "answer_latex", "input_data", "steps", "verifications", "viz")
        read_only_fields = tuple(f for f in fields if f not in ("is_saved", "note"))


def _own(request):
    return Solution.objects.filter(user=request.user).select_related("problem__problem_type", "problem__topic__chapter")


class SolutionList(ListAPIView):
    """Lịch sử lời giải của chính người dùng; ?saved=1 chỉ lấy các bài đã lưu."""
    serializer_class = SolutionListSerializer

    def get_queryset(self):
        qs = _own(self.request)
        return qs.filter(is_saved=True) if self.request.query_params.get("saved") == "1" else qs


class SolutionDetail(RetrieveUpdateAPIView):
    """Chi tiết đủ các bước và kiểm chứng; PATCH chỉ cho phép đổi is_saved và note."""
    serializer_class = SolutionDetailSerializer
    http_method_names = ["get", "patch", "head", "options"]

    def get_queryset(self):
        return _own(self.request).prefetch_related("steps", "verifications")
