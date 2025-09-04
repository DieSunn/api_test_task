from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.utils import timezone
import bcrypt

from .models import User, Role, UserRole, BusinessElement, AccessRoleRule, Session
from .serializers import RegisterSerializer, UserSerializer, LoginSerializer, AccessRoleRuleSerializer, RoleSerializer, BusinessElementSerializer
from .auth import create_session_and_token
from .auth import JWTAuthentication
from .permissions import is_admin

# Регистрация пользователя (создаёт нового пользователя с ролью "user")
# Используется для создания аккаунта. После регистрации пользователь получает роль "user" по умолчанию.
class RegisterView(APIView):
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        if not serializer.is_valid():
            # Если данные некорректны, возвращаем ошибки валидации
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        data = serializer.validated_data
        # Хешируем пароль с помощью bcrypt для безопасного хранения
        password_hash = bcrypt.hashpw(data['password'].encode(), bcrypt.gensalt()).decode()
        user = User.objects.create(
            first_name=data['first_name'],
            last_name=data.get('last_name', ''),
            middle_name=data.get('middle_name', ''),
            email=data['email'],
            password_hash=password_hash
        )
        # По умолчанию назначаем роль "user"
        role_obj, _ = Role.objects.get_or_create(name='user')
        UserRole.objects.create(user=user, role=role_obj)
        # Возвращаем сериализованные данные нового пользователя
        return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)

# Вход пользователя (выдаёт JWT-токен при успешной аутентификации)
# Проверяет email и пароль, если всё верно — создаёт сессию и возвращает JWT-токен для дальнейшей работы.
class LoginView(APIView):
    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        if not serializer.is_valid():
            # Ошибка валидации входных данных
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        data = serializer.validated_data
        try:
            user = User.objects.get(email=data['email'])
        except User.DoesNotExist:
            # Пользователь с таким email не найден
            return Response({"detail": "Неверные учетные данные"}, status=status.HTTP_401_UNAUTHORIZED)
        if not user.is_active:
            # Пользователь деактивирован (soft delete)
            return Response({"detail": "Пользователь неактивен"}, status=status.HTTP_403_FORBIDDEN)

        # Проверка пароля через bcrypt
        if not bcrypt.checkpw(data['password'].encode(), user.password_hash.encode()):
            return Response({"detail": "Неверные учетные данные"}, status=status.HTTP_401_UNAUTHORIZED)

        # Создаём сессию и токен для пользователя
        session, token = create_session_and_token(user)
        # Возвращаем токен и время его истечения
        return Response({
            "token": token,
            "token_type": "bearer",
            "expires_at": session.expires_at
        }, status=status.HTTP_200_OK)

# Выход пользователя (деактивирует сессию по токену)
# Используется для выхода из системы: токен становится неактивным, сессия завершена.
class LogoutView(APIView):
    authentication_classes = (JWTAuthentication,)

    def post(self, request):
        # JWTAuthentication устанавливает request.user и токен
        auth_header = request.headers.get("Authorization", "")
        token = auth_header.split()[1] if auth_header else None
        if not token:
            # Нет токена — пользователь не аутентифицирован
            return Response({"detail": "Не аутентифицирован"}, status=status.HTTP_401_UNAUTHORIZED)
        # Получаем payload из JWT
        import jwt
        from django.conf import settings
        try:
            payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
        except Exception:
            # Токен некорректен или истёк
            return Response({"detail": "Неверный токен"}, status=status.HTTP_401_UNAUTHORIZED)
        session_id = payload.get("session_id")
        try:
            session = Session.objects.get(id=session_id, user=request.user)
            session.is_active = False
            session.save(update_fields=['is_active'])
        except Session.DoesNotExist:
            # Сессия не найдена — возможно, уже завершена
            pass
        # Сообщаем об успешном выходе
        return Response({"detail": "Выход выполнен"}, status=status.HTTP_200_OK)

# Профиль пользователя (просмотр, редактирование, мягкое удаление)
# Позволяет просматривать, изменять и деактивировать свой профиль.
class ProfileView(APIView):
    authentication_classes = (JWTAuthentication,)

    def get(self, request):
        user = request.user
        if not user:
            # Нет пользователя — не аутентифицирован
            return Response({"detail": "Не аутентифицирован"}, status=status.HTTP_401_UNAUTHORIZED)
        # Возвращает данные пользователя
        return Response(UserSerializer(user).data)

    def put(self, request):
        user = request.user
        if not user:
            return Response({"detail": "Не аутентифицирован"}, status=status.HTTP_401_UNAUTHORIZED)
        data = request.data
        # Разрешено редактировать только определённые поля профиля
        for f in ("first_name", "last_name", "middle_name", "email"):
            if f in data:
                setattr(user, f, data[f])
        user.save()
        # Возвращаем обновлённые данные пользователя
        return Response(UserSerializer(user).data)

    def delete(self, request):
        """
        Мягкое удаление пользователя: устанавливает is_active=False и завершает все сессии пользователя.
        После этого пользователь не сможет войти в систему.
        """
        user = request.user
        if not user:
            return Response({"detail": "Не аутентифицирован"}, status=status.HTTP_401_UNAUTHORIZED)
        user.is_active = False
        user.save(update_fields=['is_active'])
        # Завершает все сессии пользователя (выход из всех устройств)
        user.sessions.update(is_active=False)
        return Response({"detail": "Пользователь деактивирован"}, status=status.HTTP_200_OK)

# Админ: CRUD для правил доступа (только для роли "admin")
# Позволяет администратору создавать и просматривать правила доступа для ролей.
class AccessRuleListCreate(APIView):
    authentication_classes = (JWTAuthentication,)

    def get(self, request):
        # Только администратор может просматривать правила доступа
        if not is_admin(request.user):
            return Response({"detail": "Доступ запрещён"}, status=status.HTTP_403_FORBIDDEN)
        rules = AccessRoleRule.objects.all()
        serializer = AccessRoleRuleSerializer(rules, many=True)
        # Возвращаем список всех правил доступа
        return Response(serializer.data)

    def post(self, request):
        # Только администратор может создавать правила доступа
        if not is_admin(request.user):
            return Response({"detail": "Доступ запрещён"}, status=status.HTTP_403_FORBIDDEN)
        serializer = AccessRoleRuleSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            # Возвращаем созданное правило доступа
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class AccessRuleDetail(APIView):
    authentication_classes = (JWTAuthentication,)

    def get(self, request, pk):
        # Только администратор может просматривать конкретное правило доступа
        if not is_admin(request.user):
            return Response({"detail": "Доступ запрещён"}, status=status.HTTP_403_FORBIDDEN)
        try:
            r = AccessRoleRule.objects.get(pk=pk)
        except AccessRoleRule.DoesNotExist:
            # Правило не найдено
            return Response({"detail": "Не найдено"}, status=status.HTTP_404_NOT_FOUND)
        # Возвращаем данные правила доступа
        return Response(AccessRoleRuleSerializer(r).data)

    def put(self, request, pk):
        # Только администратор может изменять правило доступа
        if not is_admin(request.user):
            return Response({"detail": "Доступ запрещён"}, status=status.HTTP_403_FORBIDDEN)
        try:
            r = AccessRoleRule.objects.get(pk=pk)
        except AccessRoleRule.DoesNotExist:
            return Response({"detail": "Не найдено"}, status=status.HTTP_404_NOT_FOUND)
        serializer = AccessRoleRuleSerializer(r, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            # Возвращаем обновлённые данные правила
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        # Только администратор может удалять правило доступа
        if not is_admin(request.user):
            return Response({"detail": "Доступ запрещён"}, status=status.HTTP_403_FORBIDDEN)
        try:
            r = AccessRoleRule.objects.get(pk=pk)
            r.delete()
            # Успешное удаление
            return Response(status=status.HTTP_204_NO_CONTENT)
        except AccessRoleRule.DoesNotExist:
            return Response({"detail": "Не найдено"}, status=status.HTTP_404_NOT_FOUND)
