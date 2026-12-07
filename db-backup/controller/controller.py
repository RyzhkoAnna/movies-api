import logging
import os
import queue
import threading
import time

from kubernetes import client, config, watch
from kubernetes.client.rest import ApiException

GROUP = "backup.example.com"
VERSION = "v1alpha1"
PLURAL = "databasebackups"
KIND = "DatabaseBackup"
NAMESPACE = os.environ.get("NAMESPACE", "demo")
BACKUP_IMAGE = os.environ.get("BACKUP_IMAGE", "postgres:17-alpine")
RESYNC_SECONDS = int(os.environ.get("RESYNC_SECONDS", "60"))
WATCH_TIMEOUT = 30

BACKUP_SCRIPT = """set -eu
stamp=$(date -u +%Y%m%dT%H%M%SZ)
tmp="/backups/.${PGDATABASE}-${stamp}-${HOSTNAME}.tmp"
final="/backups/${PGDATABASE}-${stamp}-${HOSTNAME}.dump"
trap 'rm -f "$tmp"' EXIT
pg_dump -Fc -f "$tmp"
mv "$tmp" "$final"
echo "Backup ready: $final"
"""

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)
log = logging.getLogger("controller")

config.load_incluster_config()
api_client = client.ApiClient()
custom_api = client.CustomObjectsApi(api_client)
batch_api = client.BatchV1Api(api_client)

work_queue = queue.Queue()
pending = set()
pending_lock = threading.Lock()


def enqueue(name):
    with pending_lock:
        if name in pending:
            return
        pending.add(name)
    work_queue.put(name)


def to_dict(obj):
    return api_client.sanitize_for_serialization(obj)


def build_cronjob(backup):
    name = backup["metadata"]["name"]
    spec = backup["spec"]
    return {
        "apiVersion": "batch/v1",
        "kind": "CronJob",
        "metadata": {
            "name": name,
            "namespace": NAMESPACE,
            "labels": {"app.kubernetes.io/managed-by": "databasebackup-controller"},
            "ownerReferences": [
                {
                    "apiVersion": f"{GROUP}/{VERSION}",
                    "kind": KIND,
                    "name": name,
                    "uid": backup["metadata"]["uid"],
                    "controller": True,
                }
            ],
        },
        "spec": {
            "schedule": spec["schedule"],
            "timeZone": spec.get("timeZone", "Etc/UTC"),
            "concurrencyPolicy": "Forbid",
            "jobTemplate": {
                "spec": {
                    "template": {
                        "spec": {
                            "restartPolicy": "Never",
                            "containers": [
                                {
                                    "name": "pg-dump",
                                    "image": BACKUP_IMAGE,
                                    "command": ["sh", "-c", BACKUP_SCRIPT],
                                    "envFrom": [
                                        {"secretRef": {"name": spec["connectionSecretName"]}}
                                    ],
                                    "volumeMounts": [
                                        {"name": "backups", "mountPath": "/backups"}
                                    ],
                                }
                            ],
                            "volumes": [
                                {
                                    "name": "backups",
                                    "persistentVolumeClaim": {
                                        "claimName": spec["backupPVCName"]
                                    },
                                }
                            ],
                        }
                    }
                }
            },
        },
    }


def managed_view(cronjob):
    spec = cronjob["spec"]
    pod = spec["jobTemplate"]["spec"]["template"]["spec"]
    container = pod["containers"][0]
    return {
        "schedule": spec.get("schedule"),
        "timeZone": spec.get("timeZone"),
        "concurrencyPolicy": spec.get("concurrencyPolicy"),
        "restartPolicy": pod.get("restartPolicy"),
        "image": container.get("image"),
        "command": container.get("command"),
        "envFrom": container.get("envFrom"),
        "volumeMounts": container.get("volumeMounts"),
        "claimName": [
            v.get("persistentVolumeClaim", {}).get("claimName")
            for v in pod.get("volumes", [])
        ],
    }


def is_owned_by(cronjob, backup):
    refs = cronjob["metadata"].get("ownerReferences") or []
    return any(
        ref.get("kind") == KIND and ref.get("uid") == backup["metadata"]["uid"]
        for ref in refs
    )


def reconcile(name):
    try:
        backup = custom_api.get_namespaced_custom_object(
            GROUP, VERSION, NAMESPACE, PLURAL, name
        )
    except ApiException as e:
        if e.status == 404:
            return
        raise

    desired = build_cronjob(backup)
    try:
        actual = to_dict(batch_api.read_namespaced_cron_job(name, NAMESPACE))
    except ApiException as e:
        if e.status != 404:
            raise
        try:
            batch_api.create_namespaced_cron_job(NAMESPACE, desired)
            log.info("CronJob %s/%s created", NAMESPACE, name)
        except ApiException as ce:
            if ce.status == 409:
                enqueue(name)
            else:
                raise
        return

    if not is_owned_by(actual, backup):
        log.warning(
            "CONFLICT: CronJob %s/%s exists and is not owned by DatabaseBackup %s",
            NAMESPACE, name, name,
        )
        return

    if managed_view(actual) != managed_view(desired):
        patch = {"spec": desired["spec"]}
        batch_api.patch_namespaced_cron_job(name, NAMESPACE, patch)
        log.info("CronJob %s/%s updated", NAMESPACE, name)
    else:
        log.info("CronJob %s/%s is up to date", NAMESPACE, name)


def name_of(obj):
    return to_dict(obj)["metadata"]["name"]


def watch_loop(list_fn, list_args, label):
    while True:
        try:
            snapshot = to_dict(list_fn(*list_args))
            for item in snapshot.get("items", []):
                enqueue(item["metadata"]["name"])
            resource_version = snapshot["metadata"]["resourceVersion"]
            while True:
                stream = watch.Watch()
                for event in stream.stream(
                    list_fn,
                    *list_args,
                    resource_version=resource_version,
                    timeout_seconds=WATCH_TIMEOUT,
                ):
                    if event["type"] in ("ADDED", "MODIFIED", "DELETED"):
                        enqueue(name_of(event["object"]))
                resource_version = stream.resource_version or resource_version
        except ApiException as e:
            if e.status == 410:
                log.info("%s watch: 410 Gone, repeating list", label)
            else:
                log.error("%s watch error: %s", label, e)
                time.sleep(5)
        except Exception as e:
            log.error("%s watch failed: %s", label, e)
            time.sleep(5)


def resync_loop():
    while True:
        time.sleep(RESYNC_SECONDS)
        try:
            backups = custom_api.list_namespaced_custom_object(
                GROUP, VERSION, NAMESPACE, PLURAL
            )
            for item in backups["items"]:
                enqueue(item["metadata"]["name"])
        except Exception as e:
            log.error("resync failed: %s", e)


def main():
    log.info("controller started, namespace=%s", NAMESPACE)
    for target, args in (
        (
            watch_loop,
            (
                custom_api.list_namespaced_custom_object,
                (GROUP, VERSION, NAMESPACE, PLURAL),
                "databasebackups",
            ),
        ),
        (
            watch_loop,
            (batch_api.list_namespaced_cron_job, (NAMESPACE,), "cronjobs"),
        ),
        (resync_loop, ()),
    ):
        threading.Thread(target=target, args=args, daemon=True).start()
    while True:
        name = work_queue.get()
        with pending_lock:
            pending.discard(name)
        try:
            reconcile(name)
        except Exception as e:
            log.error("reconcile %s failed: %s", name, e)


if __name__ == "__main__":
    main()
