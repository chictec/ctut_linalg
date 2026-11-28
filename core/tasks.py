from celery import shared_task


@shared_task
def ping() -> str:
    """Dùng cho kiểm tra sức khỏe: worker có nhận và chạy được tác vụ hay không."""
    return "pong"
