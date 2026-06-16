import pytest

from app.k8s.job_builder import build_job_manifest


def test_build_job_manifest_defaults():
    manifest = build_job_manifest(
        task_id="abc-123-def",
        job_name="test-runner-abc123de",
        image="test-runner:latest",
        namespace="default",
        env_vars={"BASE_URL": "https://example.com"},
        task_type="api_test",
    )

    assert manifest["kind"] == "Job"
    assert manifest["metadata"]["name"] == "test-runner-abc123de"
    assert manifest["metadata"]["labels"]["task-id"] == "abc-123-def"
    assert manifest["spec"]["backoffLimit"] == 0
    assert manifest["spec"]["template"]["spec"]["restartPolicy"] == "Never"

    container = manifest["spec"]["template"]["spec"]["containers"][0]
    assert container["image"] == "test-runner:latest"
    assert container["imagePullPolicy"] == "IfNotPresent"

    env_names = {e["name"] for e in container["env"]}
    assert "TASK_ID" in env_names
    assert "TEST_TYPE" in env_names
    assert "BASE_URL" in env_names


def test_build_job_manifest_custom_command():
    manifest = build_job_manifest(
        task_id="id-1",
        job_name="job-1",
        image="img:v1",
        namespace="test-ns",
        command=["pytest", "/tests", "-v"],
    )
    container = manifest["spec"]["template"]["spec"]["containers"][0]
    assert container["command"] == ["pytest", "/tests", "-v"]
    assert manifest["metadata"]["namespace"] == "test-ns"
