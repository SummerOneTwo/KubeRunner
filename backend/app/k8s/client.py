from kubernetes import client, config
from kubernetes.client import ApiException

from app.config import get_settings

_batch_api: client.BatchV1Api | None = None
_core_api: client.CoreV1Api | None = None


def init_k8s_client() -> None:
    global _batch_api, _core_api
    settings = get_settings()
    try:
        if settings.k8s_kubeconfig:
            config.load_kube_config(config_file=settings.k8s_kubeconfig)
        else:
            try:
                config.load_incluster_config()
            except config.ConfigException:
                config.load_kube_config()
    except config.ConfigException as exc:
        raise RuntimeError(f"Failed to load Kubernetes config: {exc}") from exc

    _batch_api = client.BatchV1Api()
    _core_api = client.CoreV1Api()


def get_batch_api() -> client.BatchV1Api:
    if _batch_api is None:
        init_k8s_client()
    assert _batch_api is not None
    return _batch_api


def get_core_api() -> client.CoreV1Api:
    if _core_api is None:
        init_k8s_client()
    assert _core_api is not None
    return _core_api


def check_k8s_connectivity() -> bool:
    try:
        get_core_api().get_api_resources()
        return True
    except (ApiException, RuntimeError, Exception):
        return False
