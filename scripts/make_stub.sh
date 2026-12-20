#!/bin/sh
# Builds a tiny `cps` package around CWA's real Metadata class plus test stand-ins for the
# few CWA helpers providers may use (see README), so providers can be imported and tested
# without the rest of CWA. Usage: scripts/make_stub.sh <cwa checkout> <out dir>
set -eu
src="$1"; out="$2"
here="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "$out/cps/services"
: > "$out/cps/services/__init__.py"
printf 'import os\nSTATIC_DIR = os.path.join(os.path.dirname(__file__), "static")\nUSER_AGENT = "Calibre-Web-Automated"\n' > "$out/cps/constants.py"
printf 'from . import constants  # noqa: F401\n' > "$out/cps/__init__.py"
cp "$src/cps/services/Metadata.py" "$out/cps/services/Metadata.py"
cp "$here/sdk/cps/logger.py" "$here/sdk/cps/isoLanguages.py" "$out/cps/"
cp "$here/sdk/cps/services/bookshop_metadata.py" "$out/cps/services/"
