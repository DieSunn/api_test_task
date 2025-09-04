import jwt
import bcrypt
from datetime import datetime, timedelta
from django.conf import settings
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed
from .models import User, Session
from django.utils import timezone

JWT_ALGORITHM = "HS256"

class JWTAuthentication(BaseAuthentication):
    """
    Ищет header 'Authorization: Bearer <token>'.
    Декодирует JWT и проверяет наличие Session и user.is_active.
    """
    def authenticate(self, request):
        auth_header = request.headers.get("Authorization")
        if not auth_header:
            return None  # DRF продолжит искать другие аутентификаторы или вернёт анонимного пользователя

        parts = auth_header.split()
        if len(parts) != 2 or parts[0].lower() != "bearer":
            raise AuthenticationFailed("Invalid Authorization header. Use: Bearer <token>")

        token = parts[1]
        try:
            payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[JWT_ALGORITHM])
        except jwt.ExpiredSignatureError:
            raise AuthenticationFailed("Token expired")
        except jwt.InvalidTokenError:
            raise AuthenticationFailed("Invalid token")

        user_id = payload.get("user_id")
        session_id = payload.get("session_id")
        if not user_id or not session_id:
            raise AuthenticationFailed("Invalid token payload")

        # Проверка сессии
        try:
            session = Session.objects.get(id=session_id)
        except Session.DoesNotExist:
            raise AuthenticationFailed("Session not found")

        # помечаем истёкшие
        session.touch_expired()
        if not session.is_active:
            raise AuthenticationFailed("Session is not active or expired")

        try:
            user = User.objects.get(id=user_id)
        except User.DoesNotExist:
            raise AuthenticationFailed("User not found")

        if not user.is_active:
            raise AuthenticationFailed("User inactive")

        return (user, token)

def create_session_and_token(user):
    """
    Создаёт запись Session и JWT-токен.
    """
    exp = timezone.now() + timedelta(hours=getattr(settings, "JWT_EXP_HOURS", 2))
    session = Session.objects.create(user=user, expires_at=exp)
    payload = {
        "user_id": user.id,
        "session_id": str(session.id),
        "iat": datetime.utcnow(),
        "exp": datetime.utcnow() + timedelta(hours=getattr(settings, "JWT_EXP_HOURS", 2))
    }
    token = jwt.encode(payload, settings.SECRET_KEY, algorithm=JWT_ALGORITHM)
    return session, token
