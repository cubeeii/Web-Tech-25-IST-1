# BookNest REST API — окончательная спецификация ЛР7

Base URL: `http://127.0.0.1:8000`. Все ресурсы API имеют префикс `/api/v1`.
Данные хранятся в памяти и сбрасываются при перезапуске процесса.

## Контракт

| Метод и путь | Успех | Ошибки |
| --- | --- | --- |
| `GET /health` | `200 {status}` | — |
| `GET /api/v1/books?q&genre&available_only&page&size&sort` | `200 {items,total,page,size}` | `422` |
| `GET /api/v1/books/{id}` | `200 BookRead` | `404`, `422` |
| `POST /api/v1/books` | `201 BookRead` | `404` автора, `409` ISBN, `422` данные |
| `PATCH /api/v1/books/{id}` | `200 BookRead` | `404`, `409`, `422` |
| `DELETE /api/v1/books/{id}` | `204` пустое тело | `404`, `422` |
| `GET /api/v1/authors?q&page&size` | `200 {items,total,page,size}` | `422` |
| `GET /api/v1/authors/{id}` | `200 AuthorRead` | `404`, `422` |
| `POST /api/v1/authors` | `201 AuthorRead` | `409` имя занято, `422` данные |
| `PATCH /api/v1/authors/{id}` | `200 AuthorRead` | `404`, `409`, `422` |
| `DELETE /api/v1/authors/{id}` | `204` пустое тело | `404`, `409` есть книги, `422` |
| `GET /api/v1/authors/{id}/books` | `200 BookRead[]` | `404`, `422` |

Список книг принимает поиск по названию/автору, жанр из enum, флаг наличия,
страницу от 1, размер от 1 до 100 и сортировку `title`, `-title`,
`published_year`, `-published_year`, `pages`, `-pages`, `genre,title` или
`-published_year,title`. Пагинация возвращает общее число элементов до нарезки.

`POST` и `PATCH` проверяют поля средствами Pydantic. ISBN нормализуется и
проверяется по контрольной сумме ISBN-10/ISBN-13. PATCH применяет только явно
переданные ключи; `null` для полей обновления запрещён. ISBN уникален.

Ошибки имеют один формат: `{"error":{"code":"...","message":"...","details":{...}}}`.
422 включает `details.fields[]` с путём поля и сообщением. Схемы `Create`,
`Update`, `Read` разделены; read-модель фильтрует внутренние служебные поля.
Хранилище и репозитории создаются на экземпляр приложения и доступны через
FastAPI dependencies, что позволяет изолировать приложения в тестах.

## Запуск и проверка

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
uvicorn app.main:app --reload
```

Swagger UI: `/docs`; ReDoc: `/redoc`; OpenAPI JSON: `/openapi.json`.
Проверки: `pytest -q`, `ruff check app tests scripts`, экспорт контракта:
`python scripts/export_openapi.py`.

Сценарии ручного показа Swagger и готовые запросы находятся в
[`docs/lab7/README.md`](lab7/README.md) и Postman-коллекции рядом.
