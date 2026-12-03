#!/usr/bin/env bash
# Usage: ./scripts/configure.sh sarumathi2026
# Replaces the placeholder username in the manifests with yours (lowercase for the image name).
set -euo pipefail
USER_INPUT="${1:?Usage: $0 sarumathi2026}"
USER_LOWER=$(echo "$USER_INPUT" | tr '[:upper:]' '[:lower:]')
sed -i "s|ghcr.io/sarumathi2026|ghcr.io/${USER_LOWER}|" k8s/base/kustomization.yaml
sed -i "s|github.com/sarumathi2026|github.com/${USER_INPUT}|" argocd/demo-app.yaml
echo "Configured for GitHub user: ${USER_INPUT}"
grep -n "$USER_LOWER\|$USER_INPUT" k8s/base/kustomization.yaml argocd/demo-app.yaml
