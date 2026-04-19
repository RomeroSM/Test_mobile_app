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
