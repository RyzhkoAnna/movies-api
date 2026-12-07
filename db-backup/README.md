# DatabaseBackup: резервне копіювання PostgreSQL у Kubernetes

Ця робота продовжує лабораторну № 4: резервні копії створюються для бази `movies` із Helm-релізу `movies` (namespace `movies-lab`). Контролер і його ресурси працюють у namespace `demo`.

Власний ресурс `DatabaseBackup` (CRD) і контролер на Python, який за кожним `DatabaseBackup` створює `CronJob`. За розкладом `CronJob` запускає `Job`, а `Job` запускає Pod із `pg_dump -Fc`, що записує архів `.dump` у PVC.

## Склад репозиторію

| Шлях | Призначення |
|---|---|
| `databasebackup-crd.yaml` | CRD `databasebackups.backup.example.com` |
| `databasebackup.yaml` | Приклад Custom Resource |
| `databasebackup-invalid.yaml` | Копія без `spec.schedule` для перевірки валідації |
| `controller/` | Код контролера, `requirements.txt`, `Dockerfile` |
| `k8s/namespace.yaml` | Namespace `demo` |
| `k8s/backup-pvc.yaml` | PVC `postgres-backups` для архівів |
| `k8s/rbac.yaml` | ServiceAccount, Role, RoleBinding |
| `k8s/deployment.yaml` | Deployment контролера |
| `k8s/restore-pod.yaml` | Допоміжний Pod із клієнтом PostgreSQL для перевірки відновлення |

## Встановлення

Команди виконуються з папки `db-backup`.

Кластер kind `webapp` із розгорнутим релізом `movies` (лабораторна № 4). У базі має бути хоча б один фільм: це контрольний запис для перевірки відновлення.

```bash
kubectl apply -f k8s/namespace.yaml
```

Secret із демонстраційними значеннями (у Git справжні паролі не зберігаються):

```bash
kubectl create secret generic users-db-connection -n demo \
  --from-literal=PGHOST=movies-db.movies-lab.svc.cluster.local \
  --from-literal=PGPORT=5432 \
  --from-literal=PGDATABASE=movies \
  --from-literal=PGUSER=movies \
  --from-literal=PGPASSWORD=localpass
```

PVC для архівів:

```bash
kubectl apply -f k8s/backup-pvc.yaml
```

CRD і приклад Custom Resource:

```bash
kubectl apply -f databasebackup-crd.yaml
kubectl wait --for=condition=Established crd/databasebackups.backup.example.com
```

Образ контролера (для kind без реєстру образ завантажується в кластер напряму):

```bash
docker build -t annaryzhko/databasebackup-controller:latest controller
kind load docker-image annaryzhko/databasebackup-controller:latest --name webapp
```

RBAC і Deployment контролера:

```bash
kubectl apply -f k8s/rbac.yaml
kubectl apply -f k8s/deployment.yaml
kubectl rollout status deployment/databasebackup-controller -n demo
```

Створення DatabaseBackup:

```bash
kubectl apply -f databasebackup.yaml
kubectl get databasebackup,cronjob -n demo
```

## Перевірка валідації

```bash
kubectl create --dry-run=server -f databasebackup-invalid.yaml
```

## Хто що створює

- Контролер `databasebackup-controller` створює `CronJob` для кожного `DatabaseBackup`.
- Вбудований контролер CronJob створює `Job` за розкладом.
- Вбудований контролер Job створює Pod.

## Відновлення з архіву

```bash
kubectl apply -f k8s/restore-pod.yaml
kubectl exec -n demo restore-helper -- ls /backups
kubectl exec -n demo restore-helper -- sh -c 'pg_restore --list /backups/<файл>.dump'
kubectl exec -n demo restore-helper -- createdb restoretest
kubectl exec -n demo restore-helper -- sh -c 'pg_restore -d restoretest /backups/<файл>.dump'
kubectl exec -n demo restore-helper -- psql -d restoretest -c "SELECT * FROM movies;"
```
