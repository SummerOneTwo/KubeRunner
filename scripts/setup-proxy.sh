#!/usr/bin/env bash
# 为当前 shell 设置本地代理（Clash 等默认 7890 端口）
export http_proxy=http://127.0.0.1:7890
export https_proxy=http://127.0.0.1:7890
export HTTP_PROXY=http://127.0.0.1:7890
export HTTPS_PROXY=http://127.0.0.1:7890
export ALL_PROXY=http://127.0.0.1:7890
export no_proxy=localhost,127.0.0.1,::1
export NO_PROXY=localhost,127.0.0.1,::1

echo "Proxy set to http://127.0.0.1:7890"
echo "Test: curl -fsSL https://api.github.com/zen"
