# Movies

Список фільмів до перегляду (watchlist): фільми можна додавати, оцінювати, позначати як переглянуті, змінювати та видаляти.

## Склад проєкту

| Компонент | Технології | Де лежить |
|---|---|---|
| Клієнт | HTML, CSS, JavaScript, Nginx | `frontend/` |
| API | Python 3.13, FastAPI, SQLAlchemy | `app/` |
| Міграції | Alembic, консольний застосунок `migrate.py` | `migrations/`, `Dockerfile.migrations` |
| База даних | PostgreSQL 17 | |
| Helm Chart | Helm 3 | `k8s/movies/` |

## API

| Метод | Endpoint | Опис |
|---|---|---|
| GET | `/api/movies` | Список фільмів |
| GET | `/api/movies/{id}` | Фільм за id |
| POST | `/api/movies` | Додати фільм |
| PUT | `/api/movies/{id}` | Оновити фільм |
| DELETE | `/api/movies/{id}` | Видалити фільм |
| GET | `/health` | Перевірка стану сервісу |

Swagger UI: `/docs`.

## Конфігурація

| Змінна | Хто читає | Значення |
|---|---|---|
| `DATABASE_URL` | API та міграції | `postgresql+psycopg://user:password@host:5432/db` |
| `API_BASE_URL` | клієнт у браузері | порожньо: та сама адреса, що й у сторінки |
| `API_UPSTREAM` | Nginx клієнта | адреса API, за замовчуванням `http://api:8000` |

## Тести

```bash
python -m venv .venv
source .venv/Scripts/activate   # Linux/macOS: source .venv/bin/activate
pip install -r requirements-dev.txt
pytest
```

Тести використовують тимчасову базу SQLite.

## Пакування Helm Chart

Команди виконуються з кореня репозиторію.

```bash
helm lint k8s/movies --set db.password=<пароль>
helm package k8s/movies --destination dist
```

Архів `dist/movies-<версія>.tgz` отримує версію з `k8s/movies/Chart.yaml`.

## Встановлення в Kubernetes (kind)

1. Створити кластер:

```bash
kind create cluster --config k8s/kind-webapp.yaml
```

2. Встановити NGINX Ingress Controller (F5):

```bash
helm install nic oci://ghcr.io/nginx/charts/nginx-ingress --version 2.9.1 \
  -n nginx-ingress --create-namespace \
  --set controller.service.type=NodePort \
  --set controller.service.httpPort.nodePort=30080
```

3. Встановити застосунок (пароль лише з літер і цифр):

```bash
helm upgrade --install movies k8s/movies -n movies-lab --create-namespace \
  --set db.password=<пароль> --wait --timeout 5m
```

Можна встановити і з архіву: замість `k8s/movies` вказати `dist/movies-0.1.0.tgz`.

4. Додати у файл `C:\Windows\System32\drivers\etc\hosts` рядок:

```
127.0.0.1 webapp.lab.test
```

5. Відкрити http://webapp.lab.test

## Перевірка та видалення

```bash
helm status movies -n movies-lab
kubectl get all,ingress,pvc -n movies-lab
helm uninstall movies -n movies-lab
```

Job міграцій є Helm hook, тому видаляється окремо: `kubectl delete job movies-migrations -n movies-lab`.

Пароль бази задається під час першого створення тому. Дані зберігаються на вузлі кластера в `/var/lib/movies-data`.

## CI

GitHub Actions (`.github/workflows/ci.yml`):

- збирає проєкт і запускає тести;
- збирає образи `movies-api`, `movies-frontend`, `movies-migrations` (з `main` публікує в Docker Hub, з інших гілок зберігає артефактами);
- перевіряє та пакує Helm Chart і зберігає його артефактом `helm-chart`.

Також є Azure DevOps pipeline (`azure-pipelines.yml`).
