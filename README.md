# Opportunity Map — сервер

FastAPI, SQLAlchemy, PostgreSQL 16, Alembic. [Клиент React](https://github.com/kirill1792/opportunity-map-frontend).

## Локальный запуск на macOS или Linux

Нужны Git, Python 3.12 или 3.13 и Docker Compose. Выполняйте команды в корне
репозитория сервера. Для существующей установки остановите API, сохраните
резервную копию БД и используйте прежние .env и виртуальное окружение.

```bash
git clone https://github.com/kirill1792/opportunity-map-backend.git
cd opportunity-map-backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
test -f .env || cp .env.example .env
grep -q '^JWT_SECRET=' .env || python -c 'import secrets; print("\nJWT_SECRET=" + secrets.token_urlsafe(48))' >> .env
docker compose up -d postgres
docker compose exec postgres pg_isready -U opportunity_user -d opportunity_map
```

Дождитесь сообщения accepting connections. Если PostgreSQL уже работает отдельно,
пропустите команды Docker и проверьте DATABASE_URL в .env. Для миграций и API
используется одна и та же база. Ключ JWT должен быть случайным, длиной от 32
символов. Храните его только в локальном .env. Смена ключа завершает все сессии.

### Пустая база или база под управлением Alembic

```bash
python -m alembic upgrade head
```

### Переход со старой версии с входом по ID

Только для существующей базы со старой схемой (таблицы users, student_profiles,
opportunities из предыдущей версии, без alembic_version). Проверьте адрес базы,
сделайте резервную копию. Вместо команды для пустой базы выполните один раз

```bash
python -m alembic stamp 0001
python -m alembic upgrade head
```

Первая команда отмечает уже существующую схему. Вторая добавляет поля авторизации.
Старые профили сохраняются, вход по ID закрыт. Владелец сервера может назначить
логин и пароль старой записи. Замените 7 на ID пользователя из users, а не ID
профиля. Пароль вводится дважды в терминале.

```bash
python -m app.manage_user activate kirill --id 7
```

### Запуск после миграций

```bash
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

[Проверка API](http://127.0.0.1:8000/health) · [Swagger](http://127.0.0.1:8000/docs).
Запустите клиент на порту 5173. Для остановки API нажмите Ctrl+C.
Команда `docker compose down` сохраняет данные в томе PostgreSQL.

## Авторизация и права

Регистрация через POST /auth/register создаёт пользователя и профиль в одной
транзакции. Логин без учёта регистра, 3–32 латинские буквы, цифры или символы
`_.-`. Пароль длиной 8–128 символов хранится в виде хеша Argon2id.
POST /auth/login выдаёт JWT на 120 минут (ACCESS_TOKEN_MINUTES в .env).
Передавайте его как `Authorization: Bearer <access_token>`. В Swagger нажмите
Authorize и вставьте только значение access_token. GET /auth/me возвращает логин
и роль. POST /auth/logout отзывает все токены пользователя.

- Гость видит активные возможности без персональных оценок.
- Студент редактирует свой профиль через GET и PUT /profile/me и видит свой скоринг.
- Администратор также может создавать, редактировать и архивировать возможности
  через POST, PATCH и DELETE, смотреть архив через include_inactive=true.

Новые аккаунты получают роль student. После регистрации выполните в отдельном
терминале с активным окружением одну из команд и войдите заново.

```bash
python -m app.manage_user promote kirill
# Для возврата обычных прав
python -m app.manage_user demote kirill
```

Примеры запросов находятся в [docs/api_test.http](docs/api_test.http) и
[docs/opportunities.http](docs/opportunities.http). Данные активностей демонстрационные.
Это учебная локальная конфигурация. Для публичного запуска нужны HTTPS, ограничение
частоты входа и замена демонстрационных реквизитов PostgreSQL.

## Тесты

```bash
python -m pip install -r requirements-test.txt
python -m unittest discover -s tests -v
```

Для интеграционных тестов создайте отдельную пустую базу opportunity_map_test.
Для стандартного контейнера выполните

```bash
docker compose exec postgres createdb -U opportunity_user opportunity_map_test
export TEST_DATABASE_URL=postgresql+psycopg://opportunity_user:opportunity_password@localhost:5432/opportunity_map_test
DATABASE_URL="$TEST_DATABASE_URL" python -m alembic upgrade head
python -m unittest discover -s tests -v
```

Без TEST_DATABASE_URL тесты PostgreSQL пропускаются. Тестовые транзакции откатываются.
