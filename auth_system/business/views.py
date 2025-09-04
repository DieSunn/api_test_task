from django.shortcuts import render

# Здесь можно разместить функции для рендеринга шаблонов, если они понадобятся

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from users.auth import JWTAuthentication
from users.permissions import check_permission
from .models import Product
from .serializers import ProductSerializer

class ProductListCreate(APIView):
    authentication_classes = (JWTAuthentication,)

    def get(self, request):
        # Получение списка продуктов: требуется разрешение на чтение
        # Если пользователь не аутентифицирован — возвращаем ошибку
        if not request.user:
            return Response({"detail": "Не авторизован"}, status=status.HTTP_401_UNAUTHORIZED)
        # Проверяем разрешение на чтение продуктов
        if not check_permission(request.user, 'products', 'read', obj=None):
            return Response({"detail": "Доступ запрещён"}, status=status.HTTP_403_FORBIDDEN)
        products = Product.objects.all()
        # Для демонстрации: если пользователь может читать только свои объекты, фильтрация не применяется здесь;
        # проверка разрешений выше должна учитывать объектные права, если потребуется
        serializer = ProductSerializer(products, many=True)
        return Response(serializer.data)

    def post(self, request):
        # Создание нового продукта: требуется разрешение на создание
        if not request.user:
            return Response({"detail": "Не авторизован"}, status=status.HTTP_401_UNAUTHORIZED)
        if not check_permission(request.user, 'products', 'create'):
            return Response({"detail": "Доступ запрещён"}, status=status.HTTP_403_FORBIDDEN)
        data = request.data.copy()
        # Устанавливаем владельца продукта как текущего пользователя
        data['owner'] = request.user.id
        serializer = ProductSerializer(data=data)
        if serializer.is_valid():
            serializer.save(owner=request.user)
            # Возвращаем данные созданного продукта
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        # Если данные некорректны — возвращаем ошибки валидации
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class ProductDetail(APIView):
    authentication_classes = (JWTAuthentication,)

    def get_object(self, pk):
        # Получение объекта продукта по первичному ключу
        try:
            return Product.objects.get(pk=pk)
        except Product.DoesNotExist:
            return None

    def get(self, request, pk):
        # Получение информации о конкретном продукте
        if not request.user:
            return Response({"detail": "Не авторизован"}, status=status.HTTP_401_UNAUTHORIZED)
        obj = self.get_object(pk)
        if obj is None:
            return Response({"detail": "Не найдено"}, status=status.HTTP_404_NOT_FOUND)
        # Проверяем разрешение на чтение конкретного продукта
        if not check_permission(request.user, 'products', 'read', obj=obj):
            return Response({"detail": "Доступ запрещён"}, status=status.HTTP_403_FORBIDDEN)
        return Response(ProductSerializer(obj).data)

    def put(self, request, pk):
        # Обновление информации о продукте
        if not request.user:
            return Response({"detail": "Не авторизован"}, status=status.HTTP_401_UNAUTHORIZED)
        obj = self.get_object(pk)
        if obj is None:
            return Response({"detail": "Не найдено"}, status=status.HTTP_404_NOT_FOUND)
        # Проверяем разрешение на обновление продукта
        if not check_permission(request.user, 'products', 'update', obj=obj):
            return Response({"detail": "Доступ запрещён"}, status=status.HTTP_403_FORBIDDEN)
        serializer = ProductSerializer(obj, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            # Возвращаем обновлённые данные продукта
            return Response(serializer.data)
        # Если данные некорректны — возвращаем ошибки
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        # Удаление продукта
        if not request.user:
            return Response({"detail": "Не авторизован"}, status=status.HTTP_401_UNAUTHORIZED)
        obj = self.get_object(pk)
        if obj is None:
            return Response({"detail": "Не найдено"}, status=status.HTTP_404_NOT_FOUND)
        # Проверяем разрешение на удаление продукта
        if not check_permission(request.user, 'products', 'delete', obj=obj):
            return Response({"detail": "Доступ запрещён"}, status=status.HTTP_403_FORBIDDEN)
        obj.delete()
        # Возвращаем статус успешного удаления
        return Response(status=status.HTTP_204_NO_CONTENT)
