# BookNest database — лабораторная работа №8

PostgreSQL 15+ схема BookNest, SQL-отчёты и ORM persistence для API из ЛР 7.
Часть A является независимым SQL-артефактом; прикладная схема части B создаётся Alembic.
`Base.metadata.create_all()` в API не используется.

## ER-диаграмма

```mermaid
erDiagram
    AUTHORS ||--o{ BOOKS : writes
    BOOKS ||--o{ BOOK_GENRES : categorized_as
    GENRES ||--o{ BOOK_GENRES : contains
    USERS ||--o| PROFILES : has
    USERS ||--o{ LOANS : borrows
    BOOKS ||--o{ LOANS : loaned
```

## Таблицы и удаления

| Таблица | Назначение | Основные ограничения |
|---|---|---|
| `authors` | Авторы | Уникальное имя, не пустое имя, допустимый год рождения |
| `books` | Каталог и число экземпляров | Уникальный ISBN, год/страницы/остатки в диапазонах; автор обязателен |
| `genres` | Справочник жанров | Уникальные `slug` и название |
| `book_genres` | Связь книг и жанров M:N | Составной PK; удаление книги каскадно удаляет только связь |
| `users` | Читатели | Уникальный email и имя |
| `profiles` | Расширение учётной записи 1:1 | `user_id` одновременно PK и FK; профиль удаляется вместе с пользователем |
| `loans` | Выдачи экземпляров | Срок позже даты выдачи; возврат не раньше выдачи |

Связи: автор → книги 1:N; книги ↔ жанры M:N через `book_genres`; пользователь ↔ профиль 1:1.
`books.author_id`, `loans.book_id`, `loans.user_id` используют `ON DELETE RESTRICT`, чтобы
сохранять каталог и историю выдач. `profiles.user_id` использует `CASCADE`, так как профиль
не имеет смысла без пользователя. `book_genres.book_id` использует `CASCADE` для удаления
связующего ряда, а `book_genres.genre_id` использует `RESTRICT`, чтобы не терять классификацию.

Схема находится в 3NF: атрибуты описывают только сущность своего ряда; списки жанров вынесены
в связующую таблицу; профиль отделён от пользователя с ключом 1:1; авторские сведения не
дублируются в книгах.

## Запуск части A (psql)

```powershell
$env:PGPASSWORD = "booknest"
psql -h localhost -U booknest -d booknest -v ON_ERROR_STOP=1 -f db/schema.sql
psql -h localhost -U booknest -d booknest -v ON_ERROR_STOP=1 -f db/seed.sql
psql -h localhost -U booknest -d booknest -v ON_ERROR_STOP=1 -f db/queries.sql
```

`db/seed.sql` содержит 5 авторов, 30 книг, 5 жанров, 10 пользователей и 20 выдач. Часть
выдач закрыта `returned_at`, 7 записей остаются просроченными на дату выполнения seed, прочие
активные выдачи имеют будущий срок. Даты строятся относительно `now()`.

## Ограничения, индексы и EXPLAIN

Ограничения DDL: первичные ключи всех таблиц; уникальность имени автора, email, ISBN, жанров;
NOT NULL обязательных полей; CHECK на имя, год, страницы, длину ISBN (цифры и контрольную сумму
проверяет Pydantic), остатки, email, URL
аватара и даты выдачи/возврата; FK со стратегиями удаления, описанными выше.

`ix_books_author_year` ускоряет запрос книг автора с сортировкой по году публикации.
`ix_loans_overdue` — частичный индекс только незакрытых выдач, читаемых для отчёта просрочки.
Дополнительно `uq_authors_name_lower` обеспечивает уникальность имён без учёта регистра;
два первых индекса — те, что сравниваются в плане задания.
`db/queries.sql` содержит пары `EXPLAIN (ANALYZE, BUFFERS)` для запуска до и после создания
каждого индекса. Сохранённые планы нужно получать на PostgreSQL с тем же seed и статистикой:

```sql
ANALYZE books;
ANALYZE loans;
```

План зависит от версии PostgreSQL, статистики и объёма строк. В учебном seed из 30 книг и 20
выдач оптимизатор может выбрать последовательное сканирование даже при наличии индекса; поэтому
не следует представлять синтетическое изменение плана как измеренный результат. Для отчёта
сохраните фактический вывод `EXPLAIN ANALYZE` с целевой PostgreSQL-инсталляции.

## Запуск части B (FastAPI + SQLAlchemy + Alembic)

Установите и запустите PostgreSQL, создайте пустую БД и пользователя, затем задайте строку
подключения в окружении (пароль не хранится в исходном коде):

```powershell
$env:DATABASE_URL = "postgresql+psycopg://booknest:booknest@localhost:5432/booknest"
Copy-Item .env.example .env  # one time; replace SECRET_KEY with a random value
python -m pip install -r requirements.txt
alembic upgrade head
psql -h localhost -U booknest -d booknest -v ON_ERROR_STOP=1 -f db/seed.sql
uvicorn app.main:app --reload
```

Каталог и вложенные связи загружаются через `selectinload`. Для проверки числа SQL-запросов
запустите `pytest -q`; тест списка проверяет, что число SELECT не растёт линейно с числом книг.
Логи SQL включаются через `SQL_ECHO=true`.

Миграции обратимы: `alembic downgrade -1` откатывает последнюю ревизию, `alembic upgrade head`
возвращает схему к актуальному состоянию. Новые изменения схемы оформляются новой ревизией,
а не правкой уже применённых файлов миграций.
