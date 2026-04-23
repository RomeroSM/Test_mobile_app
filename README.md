# Appsmith CE (local, production-like Docker setup)

Локальное тестовое окружение `Appsmith CE`, но с базовыми прод-компонентами:
- отдельные `MongoDB` и `Redis`;
- reverse proxy (`Nginx`);
- персистентные docker volumes;
- подготовка `mongo-keyfile` с корректными правами (через internal volume, совместимо с Windows);
- конфигурация через `.env`.

## 1) Подготовка

1. Скопировать переменные:

```powershell
Copy-Item .env.example .env
```

2. Обновить секреты в `.env` (минимум):
- `APPSMITH_ENCRYPTION_PASSWORD`
- `APPSMITH_ENCRYPTION_SALT`
- `APPSMITH_SUPERVISOR_PASSWORD`
- `MONGO_PASSWORD`

## 2) Запуск

```powershell
docker compose up -d
```

Проверка состояния:

```powershell
docker compose ps
docker compose logs -f appsmith
```

Открыть в браузере: `http://localhost`

## Troubleshooting (Windows)

- Если `mongo` падает, сделай полный пересоздание стека (включая volumes):

```powershell
docker compose down -v
docker compose up -d
```

## 3) Остановка

```powershell
docker compose down
```

С удалением томов (полный reset):

```powershell
docker compose down -v
```

## Что можно добавить дальше (ближе к production)

- TLS-терминация (например, `Caddy`/`Nginx` + сертификаты);
- внешнее хранилище бэкапов Mongo/Redis;
- мониторинг и алерты;
- ограничение доступа к `mongo`/`redis` портам (оставить только внутреннюю сеть).

## Простой вход по SQLite (login/password)

Добавлен минимальный auth-сервис на Flask с проверкой пользователя в `data/app.sqlite3`.

### Быстрый старт

1. Установить зависимости:

```powershell
py -m pip install -r requirements.txt
```

2. Инициализировать БД (если еще не создана):

```powershell
py init_sqlite_db.py
```

3. Добавить пользователя:

```powershell
py add_user.py admin 12345
```

4. Запустить auth-сервис:

```powershell
py auth_app.py
```

5. Открыть:
- форма входа: `http://localhost:5001/login`
- защищенная страница: `http://localhost:5001/app`

После успешного входа открывается доступ к приложению (ссылка на Appsmith).

## JWT auth без ролей (Flask + Appsmith)

Текущая реализация использует:
- безопасное хранение паролей как `password_hash` (PBKDF2-SHA256);
- access/refresh JWT;
- защищенные endpoint через Bearer токен.

### Подготовка

1. Установить зависимости:

```powershell
py -m pip install flask pyjwt
```

2. Проверить `.env`:
- `JWT_SECRET`
- `JWT_ALG`
- `JWT_ACCESS_TTL_MIN`
- `JWT_REFRESH_TTL_DAYS`

### API

- `POST /auth/login`
  - body: `{ "account": "...", "password": "..." }`
  - response: `{ access_token, refresh_token, token_type, expires_in, user }`
- `POST /auth/refresh`
  - body: `{ "refresh_token": "..." }`
  - response: `{ access_token, refresh_token, token_type, expires_in }`
- `GET /auth/me`
  - header: `Authorization: Bearer <access_token>`
  - response: `{ id, account }`
- `GET /app`
  - пример приватного endpoint с `jwt_required`.

### Поток в Appsmith

1. **Login query** (`POST /auth/login`):
   - OnSuccess:
     - `storeValue('token', LoginApi.data.access_token)`
     - `storeValue('refreshToken', LoginApi.data.refresh_token)`
     - `storeValue('me', LoginApi.data.user)`

2. **Авторизация запросов**:
   - для приватных API добавить header:
     - `Authorization: Bearer {{appsmith.store.token}}`

3. **Обработка 401**:
   - вызвать `POST /auth/refresh` с body:
     - `{ "refresh_token": "{{appsmith.store.refreshToken}}" }`
   - при успехе обновить `token` и `refreshToken`;
   - при неуспехе очистить store и редирект на login.
