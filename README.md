# Movies API

REST-сервіс для ведення списку фільмів до перегляду (watchlist): можна додавати фільми, оцінювати їх, позначати як переглянуті, змінювати та видаляти.

## Технології

- Python 3.13
- FastAPI
- pytest
- Docker

## API

| Метод | Endpoint | Опис |
|---|---|---|
| GET | `/api/movies` | Список фільмів |
| GET | `/api/movies/{id}` | Фільм за id |
| POST | `/api/movies` | Додати фільм |
| PUT | `/api/movies/{id}` | Оновити фільм |
| DELETE | `/api/movies/{id}` | Видалити фільм |
| GET | `/health` | Перевірка стану сервісу |

Документація: Swagger UI — `/docs`, специфікація OpenAPI — `/openapi.json`.

## Запуск у Docker

```bash
docker build -t movies-api .
docker run --rm -p 8000:8000 movies-api
```

Після запуску сервіс доступний за адресою http://localhost:8000/docs

## Локальний запуск

```bash
python -m venv .venv
source .venv/Scripts/activate   # Linux/macOS: source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload
```

## Тести

```bash
pytest
```

## CI

Azure DevOps pipeline (`azure-pipelines.yml`) запускається автоматично при push у гілку `main` і виконується на self-hosted агенті. 

Тепер є GitHub Actions.