# Auth System — Django + DRF + JWT + Custom Roles

### Запуск проекта
```bash
# Установка зависимостей
pip install -r requirements.txt

# Применение миграций
python manage.py migrate

# Создание демо-данных (роли, правила, пользователи admin/user)
python manage.py create_demo_data

# Запуск сервера
python manage.py runserver
```

После запуска сервер работает на `http://127.0.0.1:8000/`.

---

## Пользователи

### 1. Регистрация
**POST /api/auth/register/**  
```bash
curl -X POST http://127.0.0.1:8000/api/auth/register/   -H "Content-Type: application/json"   -d '{
        "first_name": "Ivan",
        "last_name": "Petrov",
        "email": "ivan@example.com",
        "password": "mypassword",
        "password_repeat": "mypassword"
      }'
```

**Ответ (201):**
```json
{
  "id": 3,
  "first_name": "Ivan",
  "last_name": "Petrov",
  "middle_name": "",
  "email": "ivan@example.com",
  "is_active": true,
  "created_at": "2025-09-04T12:00:00Z"
}
```

---

### 2. Login
**POST /api/auth/login/**  
```bash
curl -X POST http://127.0.0.1:8000/api/auth/login/   -H "Content-Type: application/json"   -d '{"email": "user@example.com", "password": "userpass"}'
```

**Ответ (200):**
```json
{
  "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6...",
  "token_type": "bearer",
  "expires_at": "2025-09-04T14:00:00Z"
}
```

---

### 3. Logout
**POST /api/auth/logout/**  
```bash
curl -X POST http://127.0.0.1:8000/api/auth/logout/   -H "Authorization: Bearer <token>"
```

**Ответ (200):**
```json
{ "detail": "Logged out" }
```

---

### 4. Профиль

#### GET /api/auth/profile/
```bash
curl -X GET http://127.0.0.1:8000/api/auth/profile/   -H "Authorization: Bearer <token>"
```

**Ответ (200):**
```json
{
  "id": 2,
  "first_name": "User",
  "last_name": "",
  "middle_name": "",
  "email": "user@example.com",
  "is_active": true,
  "created_at": "2025-09-04T10:00:00Z"
}
```

#### PUT /api/auth/profile/
```bash
curl -X PUT http://127.0.0.1:8000/api/auth/profile/   -H "Authorization: Bearer <token>"   -H "Content-Type: application/json"   -d '{"first_name": "NewName"}'
```

**Ответ (200):**
```json
{
  "id": 2,
  "first_name": "NewName",
  "last_name": "",
  "middle_name": "",
  "email": "user@example.com",
  "is_active": true,
  "created_at": "2025-09-04T10:00:00Z"
}
```

#### DELETE /api/auth/profile/
```bash
curl -X DELETE http://127.0.0.1:8000/api/auth/profile/   -H "Authorization: Bearer <token>"
```

**Ответ (200):**
```json
{ "detail": "User soft-deleted" }
```

---

## Админ: управление правилами доступа

(работает только у пользователей с ролью `admin` — например `admin@example.com` / `adminpass`)

### GET /api/auth/access-rules/
```bash
curl -X GET http://127.0.0.1:8000/api/auth/access-rules/   -H "Authorization: Bearer <admin_token>"
```

**Ответ (200):**
```json
[
  {
    "id": 1,
    "role": 1,
    "element": 1,
    "read_permission": true,
    "read_all_permission": true,
    "create_permission": true,
    "update_permission": true,
    "update_all_permission": true,
    "delete_permission": true,
    "delete_all_permission": true
  }
]
```

---

### POST /api/auth/access-rules/
```bash
curl -X POST http://127.0.0.1:8000/api/auth/access-rules/   -H "Authorization: Bearer <admin_token>"   -H "Content-Type: application/json"   -d '{
        "role": 2,
        "element": 1,
        "read_permission": true,
        "read_all_permission": false,
        "create_permission": true,
        "update_permission": false,
        "update_all_permission": false,
        "delete_permission": false,
        "delete_all_permission": false
      }'
```

**Ответ (201):**
```json
{
  "id": 2,
  "role": 2,
  "element": 1,
  "read_permission": true,
  "read_all_permission": false,
  "create_permission": true,
  "update_permission": false,
  "update_all_permission": false,
  "delete_permission": false,
  "delete_all_permission": false
}
```

---

### PUT /api/auth/access-rules/{id}/
```bash
curl -X PUT http://127.0.0.1:8000/api/auth/access-rules/2/   -H "Authorization: Bearer <admin_token>"   -H "Content-Type: application/json"   -d '{"update_permission": true}'
```

**Ответ (200):**
```json
{
  "id": 2,
  "role": 2,
  "element": 1,
  "read_permission": true,
  "read_all_permission": false,
  "create_permission": true,
  "update_permission": true,
  "update_all_permission": false,
  "delete_permission": false,
  "delete_all_permission": false
}
```

---

### DELETE /api/auth/access-rules/{id}/
```bash
curl -X DELETE http://127.0.0.1:8000/api/auth/access-rules/2/   -H "Authorization: Bearer <admin_token>"
```

**Ответ (204):** (пустое тело)

---

## Бизнес-объекты (Products)

### GET /api/products/
```bash
curl -X GET http://127.0.0.1:8000/api/products/   -H "Authorization: Bearer <token>"
```

**Ответ (200):**
```json
[
  { "id": 1, "name": "Test Product", "description": "Demo", "owner": 2, "created_at": "2025-09-04T12:10:00Z" }
]
```

---

### POST /api/products/
```bash
curl -X POST http://127.0.0.1:8000/api/products/   -H "Authorization: Bearer <token>"   -H "Content-Type: application/json"   -d '{"name": "My First Product", "description": "Cool stuff"}'
```

**Ответ (201):**
```json
{
  "id": 2,
  "name": "My First Product",
  "description": "Cool stuff",
  "owner": 2,
  "created_at": "2025-09-04T12:15:00Z"
}
```

---

### GET /api/products/{id}/
```bash
curl -X GET http://127.0.0.1:8000/api/products/2/   -H "Authorization: Bearer <token>"
```

**Ответ (200):**
```json
{
  "id": 2,
  "name": "My First Product",
  "description": "Cool stuff",
  "owner": 2,
  "created_at": "2025-09-04T12:15:00Z"
}
```

---

### PUT /api/products/{id}/
```bash
curl -X PUT http://127.0.0.1:8000/api/products/2/   -H "Authorization: Bearer <token>"   -H "Content-Type: application/json"   -d '{"description": "Updated description"}'
```

**Ответ (200):**
```json
{
  "id": 2,
  "name": "My First Product",
  "description": "Updated description",
  "owner": 2,
  "created_at": "2025-09-04T12:15:00Z"
}
```

---

### DELETE /api/products/{id}/
```bash
curl -X DELETE http://127.0.0.1:8000/api/products/2/   -H "Authorization: Bearer <token>"
```

**Ответ (204):** (пустое тело)

---

## Сценарий проверки
1. Зарегистрируйте нового пользователя.  
2. Залогиньтесь и получите токен.  
3. Создайте продукт.  
4. Попробуйте получить список продуктов.  
5. Попробуйте удалить чужой продукт — получите `403 Forbidden`.  
6. Зайдите под `admin@example.com / adminpass`, получите токен администратора.  
7. Посмотрите/измените правила доступа.  
