#!/usr/bin/env bash
# Lệnh build cho Render. Dừng ngay khi có lỗi.
set -o errexit

python -m pip install --upgrade pip || echo "Bỏ qua nâng cấp pip"
pip install -r requirements.txt

python manage.py collectstatic --noinput
python manage.py migrate --noinput
python manage.py createcachetable          # bảng cache dùng chung (khi CACHE_BACKEND=database)
python manage.py seed_course               # dữ liệu nền học phần CB003 (chạy lặp lại an toàn)
python manage.py setup_admin_groups        # nhóm quyền Giảng viên / Nhóm nghiên cứu
python manage.py ensure_superuser          # tạo quản trị viên nếu đặt biến môi trường

if [ "${SEED_DEMO:-0}" = "1" ]; then       # chỉ khi cần tài khoản mẫu (mật khẩu in trong nhật ký build)
  python manage.py seed_course --demo
fi
