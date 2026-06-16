#!/usr/bin/env bash
set -euo pipefail

CLUSTER_NAME="${KIND_CLUSTER_NAME:-kuberunner}"
IMAGE_NAME="${RUNNER_IMAGE:-test-runner:latest}"
ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"

echo "Building runner image: $IMAGE_NAME"
docker build -t "$IMAGE_NAME" "$ROOT_DIR/runner"

echo "Loading image into Kind cluster '$CLUSTER_NAME'..."
kind load docker-image "$IMAGE_NAME" --name "$CLUSTER_NAME"

echo "Runner image loaded successfully."
