#!/usr/bin/env bash
set -euo pipefail

CLUSTER_NAME="${KIND_CLUSTER_NAME:-kuberunner}"

# 若存在代理脚本则自动加载（网络受限环境）
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
if [ -f "$SCRIPT_DIR/setup-proxy.sh" ]; then
  # shellcheck source=/dev/null
  source "$SCRIPT_DIR/setup-proxy.sh"
fi

if kind get clusters 2>/dev/null | grep -qx "$CLUSTER_NAME"; then
  echo "Kind cluster '$CLUSTER_NAME' already exists."
else
  # 清理上次失败留下的残留容器，避免名称冲突
  docker rm -f "${CLUSTER_NAME}-control-plane" 2>/dev/null || true

  echo "Creating Kind cluster '$CLUSTER_NAME'..."
  kind create cluster --name "$CLUSTER_NAME"
fi

kubectl cluster-info --context "kind-${CLUSTER_NAME}"
echo "Kind cluster '$CLUSTER_NAME' is ready."
