#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BIN_DIR="${HOME}/.local/bin"
mkdir -p "${BIN_DIR}"

cat > "${BIN_DIR}/kensei" <<EOF
#!/usr/bin/env bash
exec python3 "${REPO_DIR}/play.py" "\$@"
EOF

chmod +x "${BIN_DIR}/kensei" "${REPO_DIR}/play.py"
echo "Installed 'kensei' CLI to ${BIN_DIR}/kensei"
echo "Run 'kensei --help' or 'kensei' from anywhere to play!"
