"""Lưu lời giải của người dùng đã đăng nhập để truy vết, tái lập và phân tích học tập.

Khách chưa đăng nhập: chỉ ghi SolveLog (không lưu nội dung đề bài).
"""
import hashlib
import json

from django.db import transaction

from analytics.models import LearningActivity

from .models import Problem, ProblemType, Solution, SolutionStep, SolutionVerification

ENGINE_VERSION = "0.2"
INPUT_KEYS = ("type", "method", "matrix", "matrix2", "vector", "equations", "vectors", "vectors2",
              "op", "scalar", "scalar2", "power", "param")


def persist_solution(user, payload: dict, sol: dict, duration_ms: int) -> Solution:
    """`sol` là kết quả `Solution.to_dict()` của lõi toán."""
    data = {k: str(payload[k])[:5000] for k in INPUT_KEYS if payload.get(k)}
    digest = hashlib.sha256(json.dumps(data, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()
    with transaction.atomic():
        ptype, _ = ProblemType.objects.get_or_create(code=sol["problem_type"], defaults={"name": sol["problem_type"]})
        problem = Problem.objects.create(problem_type=ptype, topic=ptype.topic, created_by=user, input_data=data, input_hash=digest)
        solution = Solution.objects.create(
            problem=problem, user=user, method=str(payload.get("method", ""))[:20], engine_version=ENGINE_VERSION,
            answer_latex=sol["answer_latex"], answer_text=sol["answer_text"], problem_latex=sol["problem_latex"],
            verified=sol["verified"], n_steps=len(sol["steps"]), duration_ms=duration_ms)
        before = ""
        steps = []
        for i, st in enumerate(sol["steps"], 1):
            latex = st["latex"]
            after = latex[-1] if latex else ""
            steps.append(SolutionStep(
                solution=solution, order=i, title=st["title"][:200],
                operation_latex=latex[0] if len(latex) > 1 else "",
                expr_before=before, expr_after=after, explanation=st["explanation"], latex=list(latex)))
            before = after or before
        SolutionStep.objects.bulk_create(steps)
        SolutionVerification.objects.bulk_create(
            SolutionVerification(solution=solution, check_name=c["name"][:200], passed=c["passed"], detail=c["detail"][:255]) for c in sol["checks"])
        LearningActivity.objects.create(user=user, activity_type=LearningActivity.Type.SOLVE, topic=ptype.topic,
                                        ref_type="solution", ref_id=str(solution.pk),
                                        metadata={"type": sol["problem_type"], "verified": sol["verified"]})
    return solution
