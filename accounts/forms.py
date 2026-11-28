"""Biểu mẫu đăng nhập có chọn vai trò (sinh viên / giảng viên)."""
from django import forms
from django.contrib.auth.forms import AuthenticationForm, PasswordChangeForm

from .models import User

ROLE_CHOICES = [(User.Role.STUDENT, "Sinh viên"), (User.Role.LECTURER, "Giảng viên")]


class RoleAuthenticationForm(AuthenticationForm):
    """Người dùng chọn vai trò trước khi đăng nhập.

    Vai trò chỉ để định hướng giao diện và tránh nhầm lẫn: quyền thật luôn lấy từ tài khoản trong CSDL.
    Nếu chọn sai vai trò, hệ thống chỉ báo sau khi tên đăng nhập và mật khẩu đúng (không lộ việc tài khoản có tồn tại hay không).
    Quản trị viên được đăng nhập ở cả hai lựa chọn.
    """

    role = forms.ChoiceField(choices=ROLE_CHOICES, initial=User.Role.STUDENT, widget=forms.RadioSelect(attrs={"class": "seg-input"}))
    error_messages = {
        **AuthenticationForm.error_messages,
        "invalid_login": "Tên đăng nhập hoặc mật khẩu không đúng.",
        "inactive": "Tài khoản này đã bị khóa. Vui lòng liên hệ quản trị viên.",
        "wrong_role": "Tài khoản này thuộc nhóm «%(actual)s», không phải «%(chosen)s». Hãy chọn đúng vai trò rồi đăng nhập lại.",
    }

    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        chosen = self.cleaned_data.get("role")
        if user.is_superuser or user.role == User.Role.ADMIN or not chosen:
            return
        if user.role != chosen:
            raise forms.ValidationError(
                self.error_messages["wrong_role"], code="wrong_role",
                params={"actual": user.get_role_display(), "chosen": dict(ROLE_CHOICES)[chosen]})


class FirstPasswordChangeForm(PasswordChangeForm):
    """Đổi mật khẩu: bắt buộc khác mật khẩu cũ (mật khẩu tạm do giảng viên cấp không được giữ lại)."""

    def clean_new_password1(self):
        pw = self.cleaned_data.get("new_password1")
        if pw and self.user.check_password(pw):
            raise forms.ValidationError("Mật khẩu mới phải khác mật khẩu hiện tại.", code="same_password")
        return pw
