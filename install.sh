#!/usr/bin/env bash
# MADF (formerly ai-setup) installer for macOS and Linux. Run from a reviewed checkout: bash ./install.sh
set -euo pipefail
base="$(cd "$(dirname "${BASH_SOURCE[0]:?Run this installer from a local checkout}")" && pwd)"
py=python3
"$py" -I -c "import sys; sys.exit(sys.version_info < (3, 9))" >/dev/null 2>&1 || py=python
"$py" -I "$base/verify.py"
exec "$py" -I "$base/install.py"
