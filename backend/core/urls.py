from django.urls import path

from .api_views import (
    ApprovedSourceListView,
    AskQuestionView,
    LoginView,
    LogoutView,
    PasswordChangeView,
    PasswordResetRequestView,
    PasswordResetConfirmView,
    EmailVerificationView,
    EmailVerificationResendView,
    ProfileView,
    RegisterView,
    csrf_token,
)
from .document_api_views import (
    ManagedSourceListView,
    ManagedSourceRetryView,
    ManagedSourceUploadView,
    ManagedSourceVectorizationView,
    VectorizationJobDetailView,
)
from .views import health

urlpatterns = [
    path("health/", health, name="health"),
    path("auth/csrf/", csrf_token, name="auth-csrf"),
    path("auth/register/", RegisterView.as_view(), name="auth-register"),
    path("auth/login/", LoginView.as_view(), name="auth-login"),
    path("auth/logout/", LogoutView.as_view(), name="auth-logout"),
    path("auth/me/", ProfileView.as_view(), name="auth-profile"),
    path("auth/password/", PasswordChangeView.as_view(), name="auth-password-change"),
    path("auth/email/verify/", EmailVerificationView.as_view(), name="auth-email-verify"),
    path("auth/email/resend/", EmailVerificationResendView.as_view(), name="auth-email-resend"),
    path("auth/password/reset/", PasswordResetRequestView.as_view(), name="auth-password-reset"),
    path("auth/password/reset/confirm/", PasswordResetConfirmView.as_view(), name="auth-password-reset-confirm"),
    path("sources/", ApprovedSourceListView.as_view(), name="approved-sources"),
    path("manage/documents/", ManagedSourceListView.as_view(), name="managed-source-list"),
    path("manage/documents/upload/", ManagedSourceUploadView.as_view(), name="managed-source-upload"),
    path("manage/documents/<uuid:source_id>/retry(", ManagedSourceRetryView.as_view(), name="managed-source-retry"),
    path("manage/documents/<uuid:source_id>/vectorize/", ManagedSourceVectorizationView.as_view(), name="managed-source-vectorize"),
    path("manage/vectorization/<int:job_id>/", VectorizationJobDetailView.as_view(), name="vectorization-job-detail"),
    path("ask/", AskQuestionView.as_view(), name="ask-question"),
]
