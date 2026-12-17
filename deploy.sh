set -euo pipefail

RELEASE_NAME="webapp"
CHART_PATH="./helm/webapp"
NAMESPACE="l3l2xn"

if ! command -v helm &> /dev/null; then
  echo "Error: Helm is not installed. Please install Helm before running this script."
  exit 1
fi

if helm status "${RELEASE_NAME}" --namespace "${NAMESPACE}" &> /dev/null; then
  echo "Release '${RELEASE_NAME}' already exists in namespace '${NAMESPACE}'. Upgrading..."
  helm upgrade "${RELEASE_NAME}" "${CHART_PATH}" --namespace "${NAMESPACE}"
else
  echo "Release '${RELEASE_NAME}' does not exist in namespace '${NAMESPACE}'. Installing..."
  helm install "${RELEASE_NAME}" "${CHART_PATH}" \
    --namespace "${NAMESPACE}" \
    --create-namespace
fi

echo ""
echo "Helm release status:"
helm status "${RELEASE_NAME}" --namespace "${NAMESPACE}"