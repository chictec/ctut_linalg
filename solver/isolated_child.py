"""Tiến trình con: đọc JSON từ stdin, giải bài, ghi JSON ra stdout. Không phụ thuộc Django."""
import json
import sys


def main() -> int:
    from solver.engine import InputError, solve  # import muộn để lỗi import được báo về cha

    payload = json.loads(sys.stdin.buffer.read().decode("utf-8"))
    try:
        out = {"kind": "ok", "solution": solve(payload).to_dict()}
    except InputError as exc:
        out = {"kind": "input_error", "error": str(exc)}
    except Exception as exc:  # noqa: BLE001 – chỉ trả tên lỗi, chi tiết ghi ở log của cha
        out = {"kind": "error", "error": type(exc).__name__}
    sys.stdout.buffer.write(json.dumps(out, ensure_ascii=False).encode("utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
