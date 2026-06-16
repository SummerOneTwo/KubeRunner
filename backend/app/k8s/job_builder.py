from typing import Any

from app.config import get_settings


def build_job_manifest(
    *,
    task_id: str,
    job_name: str,
    image: str,
    namespace: str,
    env_vars: dict[str, str] | None = None,
    command: list[str] | None = None,
    task_type: str = "api_test",
) -> dict[str, Any]:
    settings = get_settings()
    env_list = [
        {"name": "TASK_ID", "value": task_id},
        {"name": "TEST_TYPE", "value": task_type},
    ]
    for key, value in (env_vars or {}).items():
        env_list.append({"name": key, "value": str(value)})

    container: dict[str, Any] = {
        "name": "runner",
        "image": image,
        "imagePullPolicy": "IfNotPresent",
        "env": env_list,
        "resources": {
            "requests": {"cpu": "100m", "memory": "128Mi"},
            "limits": {"cpu": "500m", "memory": "512Mi"},
        },
    }
    if command:
        container["command"] = command

    return {
        "apiVersion": "batch/v1",
        "kind": "Job",
        "metadata": {
            "name": job_name,
            "namespace": namespace,
            "labels": {
                "app": "kuberunner",
                "task-id": task_id,
            },
        },
        "spec": {
            "backoffLimit": 0,
            "activeDeadlineSeconds": settings.job_timeout_seconds,
            "template": {
                "metadata": {
                    "labels": {
                        "app": "kuberunner",
                        "task-id": task_id,
                        "job-name": job_name,
                    },
                },
                "spec": {
                    "restartPolicy": "Never",
                    "containers": [container],
                },
            },
        },
    }
