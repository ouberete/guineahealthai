import logging

from django.conf import settings
from django.contrib.auth import authenticate, get_user_model, login, logout, update_session_auth_hash
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.tokens import PasswordResetTokenGenerator, default_token_generator
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import DatabaseError
from django.utils import timezone
from django.http import JsonResponse
from django.middleware.csrf import get_token
from django.utils.decorators import method_decorator
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from rest_framework import serializers, status
from rest_framework.authentication import SessionAuthentication
from rest_framework.generics import ListAPIView
from rest_framework.permissions import AllowAny, BasePermission, IsAdminUser, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

from core.email_service import EmailService
from core.models import EmailVerification, SourceDocument
from core.rag.answer import answer_from_approved_sources
from core.rag.ollama import OllamaError
from core.serializers import ApprovedSourceSerializer

logger = logging.getLogger(__name__)


class EmailVerificationTokenGenerator(PasswordResetTokenGenerator):
    key_salt = "core.EmailVerificationTokenGenerator"


email_verification_token_generator = EmailVerificationTokenGenerator()
User = get_user_model()


def user_payload(user):
    return {
        "id": user.pk,
        "email": user.email,
        "first_name": user.first_name,
        "last_name": user.last_name,
        "date_joined": user.date_joined.isoformat(),
        "is_staff": user.is_staff,
    }


@ensure_csrf_cookie
def csrf_token(request):
    return JsonResponse({"csrfToken": get_token(request)})


class RegisterSerializer(serializers.Serializer):
    first_name = serializers.CharField(max_length=150, trim_whitespace=True)
    last_name = serializers.CharField(max_length=150, trim_whitespace=True)
    email = serializers.EmailField(max_length=150)
    password = serializers.CharField(write_only=True, trim_whitespace=False, min_length=8)

    def validate_email(self, value):
        value = User.objects.normalize_email(value).lower()
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("Un compte utilise déjà cette adresse e-mail.")
        return value

    def validate_password(self, value):
        try:
            validate_password(value)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(list(exc.messages)) from exc
        return value

    def create(self, validated_data):
        email = validated_data["email"]
        return User.objects.create_user(
            username=email,
            email=email,
            password=validated_data["password"],
            first_name=validated_data["first_name"],
            last_name=validated_data["last_name"],
        )


class ProfileSerializer(serializers.Serializer):
    first_name = serializers.CharField(max_length=150, trim_whitespace=True)
    last_name = serializers.CharField(max_length=150, trim_whitespace=True)
    email = serializers.EmailField(max_length=150)

    def validate_email(self, value):
        value = User.objects.normalize_email(value).lower()
        if value != self.instance.email.lower():
            raise serializers.ValidationError(
                "La modification de l'adresse e-mail nécessite une confirmation dédiée."
            )
        return value

    def update(self, instance, validated_data):
        for field, value in validated_data.items():
            setattr(instance, field, value)
        instance.username = instance.email
        instance.save(update_fields=["first_name", "last_name", "email", "username"])
        return instance


class PasswordChangeSerializer(serializers.Serializer):
    current_password = serializers.CharField(write_only=True, trim_whitespace=False)
    new_password = serializers.CharField(write_only=True, trim_whitespace=False, min_length=8)

    def validate_current_password(self, value):
        if not self.context["request"].user.check_password(value):
            raise serializers.ValidationError("Le mot de passe actuel est incorrect.")
        return value

    def validate_new_password(self, value):
        try:
            validate_password(value, user=self.context["request"].user)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(list(exc.messages)) from exc
        return value


class RegisterThrottle(AnonRateThrottle):
    scope = "auth_register"


class RegisterView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [RegisterThrottle]
    authentication_classes = []

    @method_decorator(csrf_protect)
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        EmailVerification.objects.create(user=user)
        try:
            send_verification_email(user)
        except Exception:
            logger.exception("Échec d'envoi de l'e-mail de vérification.")
        return Response(
            {"detail": "Votre inscription est enregistrée. Consultez votre boîte e-mail pour confirmer votre adresse avant de vous connecter."},
            status=status.HTTP_201_CREATED,
        )


class LoginThrottle(AnonRateThrottle):
    scope = "auth_login"


class LoginView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [LoginThrottle]

    @method_decorator(csrf_protect)
    def post(self, request):
        email = str(request.data.get("email", "")).strip().lower()
        password = request.data.get("password", "")
        if not email or not isinstance(password, str) or not password:
            return Response(
                {"detail": "Renseignez votre adresse e-mail et votre mot de passe."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        user = authenticate(request, username=email, password=password)
        if user is None:
            return Response(
                {"detail": "Adresse e-mail ou mot de passe incorrect. Si vous venez de créer votre compte, pensez à confirmer votre adresse e-mail."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if not user.is_active:
            return Response(
                {"detail": "Ce compte est désactivé. Contactez l’assistance."},
                status=status.HTTP_403_FORBIDDEN,
            )
        if not is_email_verified(user):
            return Response(
                {"detail": "Confirmez votre adresse e-mail à partir du lien reçu avant de vous connecter."},
                status=status.HTTP_403_FORBIDDEN,
            )
        login(request, user)
        return Response({"user": user_payload(user)})


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]
    authentication_classes = [SessionAuthentication]

    def post(self, request):
        logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)


class ProfileView(APIView):
    permission_classes = [IsAuthenticated]
    authentication_classes = [SessionAuthentication]

    def get(self, request):
        return Response({"user": user_payload(request.user)})

    def patch(self, request):
        serializer = ProfileSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response({"user": user_payload(user)})


class PasswordChangeView(APIView):
    permission_classes = [IsAuthenticated]
    authentication_classes = [SessionAuthentication]

    def post(self, request):
        serializer = PasswordChangeSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        request.user.set_password(serializer.validated_data["new_password"])
        request.user.save(update_fields=["password"])
        update_session_auth_hash(request, request.user)
        return Response({"detail": "Votre mot de passe a été modifié."})



def is_email_verified(user):
    try:
        verification = user.email_verification
    except EmailVerification.DoesNotExist:
        # Les comptes créés avant l'introduction de cette vérification restent valides.
        return True
    return verification.verified_at is not None


def send_verification_email(user):
    if not settings.SITE_URL:
        raise RuntimeError("SITE_URL doit être défini pour envoyer les liens de confirmation.")
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = email_verification_token_generator.make_token(user)
    verification_url = (
        f"{settings.SITE_URL}/email/verification?uid={uid}&token={token}"
    )
    return EmailService.send_template(
        "Confirmez votre adresse e-mail — Guinea Health AI",
        "emails/email_verification.html",
        {"user": user, "verification_url": verification_url},
        [user.email],
    )


class EmailVerificationView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    @method_decorator(csrf_protect)
    def post(self, request):
        uid = request.data.get("uid", "")
        token = request.data.get("token", "")
        if not isinstance(uid, str) or not isinstance(token, str) or not uid or not token:
            return Response({"detail": "Ce lien de confirmation est invalide ou a expiré."}, status=status.HTTP_400_BAD_REQUEST)
        try:
            user_id = force_str(urlsafe_base64_decode(uid))
            user = User.objects.get(pk=user_id, is_active=True)
            verification = user.email_verification
        except (TypeError, ValueError, OverflowError, User.DoesNotExist, EmailVerification.DoesNotExist):
            return Response({"detail": "Ce lien de confirmation est invalide ou a expiré."}, status=status.HTTP_400_BAD_REQUEST)
        if not email_verification_token_generator.check_token(user, token):
            return Response({"detail": "Ce lien de confirmation est invalide ou a expiré."}, status=status.HTTP_400_BAD_REQUEST)
        if verification.verified_at is not None:
            return Response({"detail": "Cette adresse e-mail a déjà été confirmée."})
        verification.verified_at = timezone.now()
        verification.save(update_fields=["verified_at"])
        return Response({"detail": "Votre adresse e-mail est confirmée. Vous pouvez maintenant vous connecter."})


class EmailVerificationResendSerializer(serializers.Serializer):
    email = serializers.EmailField(max_length=150)


class EmailVerificationResendThrottle(AnonRateThrottle):
    scope = "auth_email_resend"


class EmailVerificationResendView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [EmailVerificationResendThrottle]

    @method_decorator(csrf_protect)
    def post(self, request):
        serializer = EmailVerificationResendSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = User.objects.filter(
            email__iexact=serializer.validated_data["email"].strip().lower(),
            is_active=True,
            email_verification__isnull=False,
            email_verification__verified_at__isnull=True,
        ).select_related("email_verification").first()
        if user:
            try:
                send_verification_email(user)
            except Exception:
                logger.exception("Échec du renvoi de l'e-mail de vérification.")
        return Response({
            "detail": "Si cette adresse correspond à un compte en attente de confirmation, un nouvel e-mail vient de lui être envoyé."
        })


class PasswordResetRequestSerializer(serializers.Serializer):
    email = serializers.EmailField(max_length=150)


class PasswordResetConfirmSerializer(serializers.Serializer):
    uid = serializers.CharField()
    token = serializers.CharField()
    new_password = serializers.CharField(write_only=True, trim_whitespace=False, min_length=8)

    def validate_new_password(self, value):
        try:
            validate_password(value)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(list(exc.messages)) from exc
        return value


class PasswordResetRequestThrottle(AnonRateThrottle):
    scope = "auth_password_reset"


class PasswordResetRequestView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [PasswordResetRequestThrottle]

    @method_decorator(csrf_protect)
    def post(self, request):
        serializer = PasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"].strip().lower()
        user = User.objects.filter(email__iexact=email, is_active=True).first()
        if user is not None and not is_email_verified(user):
            user = None

        # Même réponse que l'adresse existe ou non, pour éviter l'énumération.
        if user:
            try:
                if not settings.SITE_URL:
                    raise RuntimeError("SITE_URL doit être défini pour envoyer les liens de réinitialisation.")
                uid = urlsafe_base64_encode(force_bytes(user.pk))
                token = default_token_generator.make_token(user)
                reset_url = (
                    f"{settings.SITE_URL}/mot-de-passe/reinitialiser"
                    f"?uid={uid}&token={token}"
                )
                EmailService.send_template(
                    "Réinitialisation du mot de passe — Guinea Health AI",
                    "emails/password_reset.html",
                    {"user": user, "reset_url": reset_url},
                    [user.email],
                )
            except Exception:
                # Ne pas révéler si l'adresse correspond à un compte existant.
                logger.exception("Échec d'envoi de l'e-mail de réinitialisation.")

        return Response({
            "detail": "Si un compte actif correspond à cette adresse, un lien de réinitialisation vient de lui être envoyé."
        })


class PasswordResetConfirmView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    @method_decorator(csrf_protect)
    def post(self, request):
        serializer = PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            user_id = force_str(urlsafe_base64_decode(serializer.validated_data["uid"]))
            user = User.objects.get(pk=user_id, is_active=True)
        except (TypeError, ValueError, OverflowError, User.DoesNotExist):
            return Response(
                {"detail": "Ce lien de réinitialisation est invalide ou a expiré."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        token = serializer.validated_data["token"]
        if not default_token_generator.check_token(user, token):
            return Response(
                {"detail": "Ce lien de réinitialisation est invalide ou a expiré."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            validate_password(serializer.validated_data["new_password"], user=user)
        except DjangoValidationError as exc:
            return Response(
                {"new_password": list(exc.messages)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user.set_password(serializer.validated_data["new_password"])
        user.save(update_fields=["password"])
        return Response({"detail": "Votre mot de passe a été réinitialisé. Vous pouvez maintenant vous connecter."})


class AskQuestionSerializer(serializers.Serializer):
    question = serializers.CharField(
        max_length=2000,
        allow_blank=False,
        trim_whitespace=True,
    )

    def validate_question(self, value):
        if not value.strip():
            raise serializers.ValidationError("La question ne peut pas être vide.")
        return value.strip()


class HasVerifiedEmail(BasePermission):
    message = "Confirmez votre adresse e-mail pour utiliser l’assistant santé."

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and is_email_verified(request.user))


class AskQuestionThrottle(AnonRateThrottle):
    scope = "health_ask"


class AskQuestionView(APIView):
    permission_classes = [IsAuthenticated, HasVerifiedEmail]
    throttle_classes = [AskQuestionThrottle]

    def post(self, request):
        serializer = AskQuestionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            result = answer_from_approved_sources(serializer.validated_data["question"])
        except OllamaError:
            return Response(
                {
                    "error": "Le service de réponse est momentanément indisponible. Réessayez plus tard.",
                    "grounded": False,
                    "sources": [],
                },
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        except DatabaseError:
            return Response(
                {
                    "error": "Le service documentaire est momentanément indisponible.",
                    "grounded": False,
                    "sources": [],
                },
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        return Response(result, status=status.HTTP_200_OK)


class ApprovedSourceListView(ListAPIView):
    serializer_class = ApprovedSourceSerializer
    permission_classes = [IsAdminUser]
    pagination_class = None

    def get_queryset(self):
        return SourceDocument.objects.filter(
            status=SourceDocument.Status.APPROVED
        ).order_by("-reviewed_at")
