"""Lõi toán học Module 1: giải Đại số tuyến tính có lời giải từng bước (SymPy)."""
from __future__ import annotations

from typing import Any, Dict

from .core import InputError, Solution
from .determinant import solve_determinant
from .eigen import solve_eigen
from .independence import solve_independence
from .exprparse import parse_linear_forms, parse_param_system, parse_quadratic_form
from .linear_map import solve_linear_map
from .matrix_calc import solve_matrix_expression
from .matrix_ops import solve_inverse, solve_rank
from .parametric import solve_parametric_system
from .parsing import parse_equations, parse_matrix, parse_number, parse_vector, parse_vectors
from .quadratic import solve_quadratic_form
from .systems import solve_system
from .vector_space import solve_basis_change, solve_coordinates, solve_subspace

PROBLEM_TYPES = ("determinant", "inverse", "rank", "system", "eigen", "independence",
                 "matrix_expr", "parametric", "coordinates", "basis_change", "subspace", "linear_map", "quadratic")

__all__ = ["solve", "InputError", "Solution", "PROBLEM_TYPES"]


def solve(payload: Dict[str, Any]) -> Solution:
    """Điểm vào duy nhất của lõi toán.

    payload: {"type", "matrix", "vector", "equations", "vectors", "method"} (đều là chuỗi).
    """
    ptype = (payload.get("type") or "").strip()
    method = (payload.get("method") or "auto").strip()
    if ptype not in PROBLEM_TYPES:
        raise InputError("Dạng bài không được hỗ trợ.")

    if ptype == "determinant":
        return solve_determinant(parse_matrix(payload.get("matrix", ""), "Ma trận A"), method)
    if ptype == "inverse":
        return solve_inverse(parse_matrix(payload.get("matrix", ""), "Ma trận A"))
    if ptype == "rank":
        return solve_rank(parse_matrix(payload.get("matrix", ""), "Ma trận A"))
    if ptype == "eigen":
        return solve_eigen(parse_matrix(payload.get("matrix", ""), "Ma trận A", max_dim=4))
    if ptype == "independence":
        return solve_independence(parse_vectors(payload.get("vectors", "")))
    if ptype == "matrix_expr":
        op = (payload.get("op") or "add").strip()
        A = parse_matrix(payload.get("matrix", ""), "Ma trận A")
        B = parse_matrix(payload["matrix2"], "Ma trận B") if (payload.get("matrix2") or "").strip() else None
        num = lambda key: parse_number(payload[key]) if (payload.get(key) or "").strip() else None  # noqa: E731
        power = payload.get("power")
        return solve_matrix_expression(A, B, op, num("scalar"), num("scalar2"),
                                       int(str(power).strip()) if str(power or "").strip().lstrip("-").isdigit() else None)
    if ptype == "parametric":
        A, b, names, t = parse_param_system(payload.get("equations", ""), payload.get("param", "m"))
        return solve_parametric_system(A, b, names, t)
    if ptype == "coordinates":
        return solve_coordinates(parse_vectors(payload.get("vectors", "")), parse_vector(payload.get("vector", ""), "Vector v"))
    if ptype == "basis_change":
        return solve_basis_change(parse_vectors(payload.get("vectors", "")), parse_vectors(payload.get("vectors2", "")))
    if ptype == "subspace":
        if (payload.get("equations") or "").strip():
            A, b, names = parse_equations(payload["equations"])
            return solve_subspace(A, b, names)
        return solve_subspace(vectors=parse_vectors(payload.get("vectors", "")))
    if ptype == "linear_map":
        mode = method if method in ("formula", "images", "matrix") else "formula"
        if mode == "formula":
            A, names = parse_linear_forms(payload.get("equations", ""))
            return solve_linear_map("formula", A=A, names=names)
        if mode == "images":
            return solve_linear_map("images", basis=parse_vectors(payload.get("vectors", "")),
                                    images=parse_vectors(payload.get("vectors2", "")))
        basis = parse_vectors(payload["vectors"]) if (payload.get("vectors") or "").strip() else None
        return solve_linear_map("matrix", A=parse_matrix(payload.get("matrix", ""), "Ma trận A"), basis=basis)
    if ptype == "quadratic":
        if (payload.get("matrix") or "").strip():
            A = parse_matrix(payload["matrix"], "Ma trận A")
            return solve_quadratic_form(A, [f"x{i + 1}" for i in range(A.rows)])
        A, names = parse_quadratic_form(payload.get("equations", ""))
        return solve_quadratic_form(A, names)
    # system
    gm = method if method in ("gauss", "cramer") else "gauss"
    if (payload.get("equations") or "").strip():
        A, b, names = parse_equations(payload["equations"])
        return solve_system(A, b, gm, names)
    A = parse_matrix(payload.get("matrix", ""), "Ma trận hệ số A")
    b = parse_vector(payload.get("vector", ""), "Cột hệ số tự do b")
    return solve_system(A, b, gm)
