"""Cấu hình Django. Mọi giá trị nhạy cảm đọc từ biến môi trường (không hard-code)."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

# Nạp tệp .env (nếu có) để chạy trong PyCharm/Windows mà không phải cấu hình biến môi trường thủ công.
# Biến môi trường thật của hệ thống luôn được ưu tiên hơn giá trị trong .env.
ENV_FILE = BASE_DIR / ".env"
_DOTENV_MISSING = False
try:
    from dotenv import load_dotenv
    load_dotenv(ENV_FILE, override=False, encoding="utf-8-sig")  # utf-8-sig: chịu được .env lưu từ Notepad có BOM
except ImportError:
    _DOTENV_MISSING = True


def _config_hint() -> str:
    """Giải thích vì sao cấu hình không đọc được, để người dùng biết cần làm gì."""
    if _DOTENV_MISSING:
        return "Gói python-dotenv chưa được cài trong môi trường đang chạy. Hãy chạy: pip install -r requirements.txt"
    if not ENV_FILE.exists():
        return f"Không tìm thấy tệp {ENV_FILE}. Hãy sao chép .env.example thành .env (copy .env.example .env) rồi sửa giá trị."
    return f"Tệp {ENV_FILE} có tồn tại nhưng thiếu khóa cần thiết (kiểm tra tên khóa và không có dấu cách thừa)."


def _require(name: str) -> str:
    value = os.environ.get(name, "")
    if not value:
        raise RuntimeError(f"Thiếu biến cấu hình {name}. {_config_hint()}")
    return value


def env_list(name, default=""):
    return [x.strip() for x in os.environ.get(name, default).split(",") if x.strip()]


DEBUG = os.environ.get("DJANGO_DEBUG", "0") == "1"

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "")
if not SECRET_KEY:
    if DEBUG:
        SECRET_KEY = "dev-only-insecure-key"
    else:
        raise RuntimeError("Thiếu DJANGO_SECRET_KEY (bắt buộc khi DJANGO_DEBUG khác 1). " + _config_hint())

ALLOWED_HOSTS = env_list("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1" if DEBUG else "")
CSRF_TRUSTED_ORIGINS = env_list("DJANGO_CSRF_TRUSTED_ORIGINS")

# Render tự đặt RENDER_EXTERNAL_HOSTNAME (ví dụ ctut-linalg.onrender.com)
RENDER_HOST = os.environ.get("RENDER_EXTERNAL_HOSTNAME", "")
if RENDER_HOST:
    ALLOWED_HOSTS.append(RENDER_HOST)
    CSRF_TRUSTED_ORIGINS.append(f"https://{RENDER_HOST}")
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")  # Render kết thúc TLS ở proxy

# Các website được phép nhúng (iframe) và gọi API từ trình duyệt, ví dụ https://khoa.ctuet.edu.vn
EMBED_ORIGINS = env_list("SOLVER_EMBED_ORIGINS")
# Giới hạn số yêu cầu giải toán mỗi phút cho mỗi địa chỉ IP
SOLVER_RATE_LIMIT_PER_MIN = int(os.environ.get("SOLVER_RATE_LIMIT_PER_MIN", "60"))
# Trực quan hóa: kéo thanh trượt gửi nhiều yêu cầu nhỏ (mỗi yêu cầu vài ms), nên giới hạn cao hơn của solver.
# Tính theo tài khoản nếu đã đăng nhập, theo IP nếu chưa.
VIZ_RATE_LIMIT_PER_MIN = int(os.environ.get("VIZ_RATE_LIMIT_PER_MIN", "3000"))
# Số reverse proxy tin cậy đứng trước ứng dụng (Render: 1). Dùng để lấy đúng IP người gọi từ X-Forwarded-For; 0 = không tin.
TRUSTED_PROXY_COUNT = int(os.environ.get("TRUSTED_PROXY_COUNT", "0"))

_BASE_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "api",
    "accounts",
    "core",
    "courses",
    "library",
    "assessment",
    "solver",          # Module 1
    "visualization",
    "classroom",   # Module 2
    "tutor",           # Module 3
    "analytics",
    "research",
    "standardization",
]

# ---- Giao diện trang quản trị: unfold (mặc định) | jazzmin | default ----
ADMIN_THEME = os.environ.get("ADMIN_THEME", "unfold").lower()
_THEME_APPS = {
    "unfold": ["adminui", "unfold", "unfold.contrib.filters"],  # adminui chứa bảng điều khiển tùy biến; phải đứng trước unfold
    "jazzmin": ["jazzmin"],
    "default": [],
}
if ADMIN_THEME not in _THEME_APPS:
    raise RuntimeError(f"ADMIN_THEME phải là một trong {sorted(_THEME_APPS)}, đang là '{ADMIN_THEME}'.")
INSTALLED_APPS = _THEME_APPS[ADMIN_THEME] + _BASE_APPS

# Kiểm tra độ mạnh mật khẩu khi người dùng tự đặt/đổi (không áp dụng cho mật khẩu tạm do hệ thống sinh ngẫu nhiên)
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 8}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

AUTH_USER_MODEL = "accounts.User"
LOGIN_URL = "login"
LOGIN_REDIRECT_URL = "dashboard"
LOGOUT_REDIRECT_URL = "solver:index"

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "accounts.middleware.ForcePasswordChangeMiddleware",  # sau Session/Auth/Message: cần request.user, session và messages
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "solver.middleware.EmbedHeadersMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "DIRS": [BASE_DIR / "templates"],
    "APP_DIRS": True,
    "OPTIONS": {"context_processors": [
        "django.template.context_processors.request",
        "django.contrib.auth.context_processors.auth",
        "django.contrib.messages.context_processors.messages",
    ]},
}]

# Cơ sở dữ liệu. Thứ tự ưu tiên:
#   1) DATABASE_URL (Render/PostgreSQL), ví dụ postgresql://user:pass@host:5432/dbname
#   2) DB_ENGINE = sqlite (phát triển) | postgres | mysql kèm DB_NAME, DB_USER, DB_PASSWORD, DB_HOST, DB_PORT
DATABASE_URL = os.environ.get("DATABASE_URL", "")
DB_ENGINE = "postgres" if DATABASE_URL else os.environ.get("DB_ENGINE", "sqlite")
if DATABASE_URL:
    import dj_database_url
    DATABASES = {"default": dj_database_url.parse(DATABASE_URL, conn_max_age=int(os.environ.get("DB_CONN_MAX_AGE", "60")),
                                                  conn_health_checks=True)}
elif DB_ENGINE == "sqlite":
    DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": os.environ.get("SOLVER_DB_PATH", BASE_DIR / "db.sqlite3")}}
else:
    _engines = {"postgres": "django.db.backends.postgresql", "mysql": "django.db.backends.mysql"}
    DATABASES = {"default": {
        "ENGINE": _engines[DB_ENGINE],
        "NAME": _require("DB_NAME"),
        "USER": os.environ.get("DB_USER", ""),
        "PASSWORD": os.environ.get("DB_PASSWORD", ""),
        "HOST": os.environ.get("DB_HOST", "localhost"),
        "PORT": os.environ.get("DB_PORT", ""),
        "OPTIONS": ({"charset": "utf8mb4", "init_command": "SET sql_mode='STRICT_TRANS_TABLES'"} if DB_ENGINE == "mysql" else {}),
        "CONN_MAX_AGE": int(os.environ.get("DB_CONN_MAX_AGE", "60")),
        "TEST": {"CHARSET": "utf8mb4", "COLLATION": "utf8mb4_unicode_ci"} if DB_ENGINE == "mysql" else {},
    }}

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ["rest_framework.authentication.SessionAuthentication"],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
}

LANGUAGE_CODE = "vi"
TIME_ZONE = "Asia/Ho_Chi_Minh"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
MEDIA_URL = "media/"
MEDIA_ROOT = os.environ.get("MEDIA_ROOT", BASE_DIR / "media")
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

if not DEBUG:
    STORAGES = {
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
    }
    WHITENOISE_MANIFEST_STRICT = False  # thiếu một tệp tham chiếu trong CSS không làm hỏng cả trang
    SECURE_CONTENT_TYPE_NOSNIFF = True
    SESSION_COOKIE_SECURE = os.environ.get("DJANGO_HTTPS", "1") == "1"
    CSRF_COOKIE_SECURE = SESSION_COOKIE_SECURE

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {"std": {"format": "%(asctime)s %(levelname)s %(name)s: %(message)s"}},
    "handlers": {"console": {"class": "logging.StreamHandler", "formatter": "std"}},
    "loggers": {"solver": {"handlers": ["console"], "level": os.environ.get("SOLVER_LOG_LEVEL", "INFO")}},
}


# ---- Redis: cache (giới hạn tần suất dùng chung giữa các worker) và Celery ----
REDIS_URL = os.environ.get("REDIS_URL", "")
if REDIS_URL:
    CACHES = {"default": {"BACKEND": "django.core.cache.backends.redis.RedisCache",
                          "LOCATION": os.environ.get("CACHE_REDIS_URL", REDIS_URL.rsplit("/", 1)[0] + "/2")}}
elif os.environ.get("CACHE_BACKEND", "") == "database":
    # Không có Redis (ví dụ Render miễn phí): dùng bảng trong CSDL để giới hạn tần suất và lưu kết quả tác vụ
    # dùng chung giữa các tiến trình. Tạo bảng bằng: python manage.py createcachetable
    CACHES = {"default": {"BACKEND": "django.core.cache.backends.db.DatabaseCache", "LOCATION": "django_cache"}}
CELERY_BROKER_URL = os.environ.get("CELERY_BROKER_URL", (REDIS_URL.rsplit("/", 1)[0] + "/0") if REDIS_URL else "memory://")
CELERY_RESULT_BACKEND = os.environ.get("CELERY_RESULT_BACKEND", (REDIS_URL.rsplit("/", 1)[0] + "/1") if REDIS_URL else "cache+memory://")
CELERY_TASK_ALWAYS_EAGER = os.environ.get("CELERY_TASK_ALWAYS_EAGER", "0") == "1"  # chạy đồng bộ khi phát triển/kiểm thử
CELERY_TASK_STORE_EAGER_RESULT = True  # cần để đọc kết quả khi chạy eager (phát triển/kiểm thử)
CELERY_TASK_SERIALIZER = CELERY_RESULT_SERIALIZER = "json"
CELERY_ACCEPT_CONTENT = ["json"]
CELERY_RESULT_EXPIRES = 3600
CELERY_TASK_TRACK_STARTED = True
CELERY_BROKER_CONNECTION_RETRY_ON_STARTUP = True
SOLVER_TASK_SOFT_LIMIT = int(os.environ.get("SOLVER_TASK_SOFT_LIMIT", "30"))

# Celery không hỗ trợ chính thức Windows: pool prefork không chạy ổn, soft/hard time limit không có hiệu lực
# ở pool solo/threads. Trên Windows dùng pool threads và chạy mỗi bài trong tiến trình con có hạn thời gian.
_IS_WINDOWS = os.name == "nt"
CELERY_WORKER_POOL = os.environ.get("CELERY_WORKER_POOL", "threads" if _IS_WINDOWS else "prefork")
CELERY_WORKER_CONCURRENCY = int(os.environ.get("CELERY_WORKER_CONCURRENCY", "4" if _IS_WINDOWS else "2"))
SOLVER_TASK_ISOLATE = os.environ.get("SOLVER_TASK_ISOLATE", "1" if _IS_WINDOWS else "0") == "1"


# ---- Cấu hình giao diện quản trị ----
from config.admin_nav import NAVIGATION  # noqa: E402

_BLUE = {"50": "oklch(97% 0.014 254.604)", "100": "oklch(93.2% 0.032 255.585)", "200": "oklch(88.2% 0.059 254.128)",
         "300": "oklch(80.9% 0.105 251.813)", "400": "oklch(70.7% 0.165 254.624)", "500": "oklch(62.3% 0.214 259.815)",
         "600": "oklch(54.6% 0.245 262.881)", "700": "oklch(48.8% 0.243 264.376)", "800": "oklch(42.4% 0.199 265.638)",
         "900": "oklch(37.9% 0.146 265.522)", "950": "oklch(28.2% 0.091 267.935)"}

UNFOLD = {
    "SITE_TITLE": "LATS-AI · Quản trị",
    "SITE_HEADER": "LATS-AI",
    "SITE_SUBHEADER": "Đại số tuyến tính – CTUT",
    "SITE_URL": "/",
    "SITE_SYMBOL": "functions",
    "SHOW_HISTORY": True,
    "SHOW_VIEW_ON_SITE": False,
    "ENVIRONMENT": "core.admin_site.environment_callback",
    "DASHBOARD_CALLBACK": "core.admin_site.dashboard_callback",
    "COLORS": {"primary": _BLUE},
    "SIDEBAR": {"show_search": True, "show_all_applications": False, "navigation": NAVIGATION},
}

# Cấu hình khi ADMIN_THEME=jazzmin (giữ phong cách dự án trước của bạn)
JAZZMIN_SETTINGS = {
    "site_title": "LATS-AI · Quản trị",
    "site_header": "LATS-AI",
    "site_brand": "LATS-AI · ĐSTT",
    "welcome_sign": "Quản trị hệ thống Đại số tuyến tính – CTUT",
    "copyright": "Đề tài NCKH cấp cơ sở 2026 – CTUT",
    "search_model": ["accounts.User", "courses.ClassSection", "assessment.Question"],
    "topmenu_links": [
        {"name": "Trang chủ", "url": "admin:index", "permissions": ["accounts.view_user"]},
        {"name": "Giải toán từng bước", "url": "/", "new_window": True},
    ],
    "order_with_respect_to": ["courses", "library", "assessment", "solver", "visualization", "tutor", "analytics",
                              "research", "standardization", "accounts", "auth", "core"],
    "icons": {
        "auth": "fas fa-users-cog", "accounts.User": "fas fa-user", "courses.ClassSection": "fas fa-chalkboard-teacher",
        "courses.Enrollment": "fas fa-user-graduate", "assessment.Question": "fas fa-question-circle",
        "assessment.Assessment": "fas fa-clipboard-check", "solver.Solution": "fas fa-calculator",
        "research.Experiment": "fas fa-flask",
    },
    "show_ui_builder": False,
    "related_modal_active": True,
    "navigation_expanded": False,
}
JAZZMIN_UI_TWEAKS = {
    "navbar": "navbar-info navbar-dark", "sidebar": "sidebar-dark-info", "brand_colour": "navbar-info",
    "accent": "accent-info", "theme": "simplex", "body_small_text": True,
}
