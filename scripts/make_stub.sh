#!/bin/sh
# Builds a tiny `cps` package around CWA 5's Metadata class (a copy in scripts/sdk, kept in
# step with CWA) plus test stand-ins for the few CWA helpers providers may use (see README),
# so providers can be imported and tested without the rest of CWA.
# Usage: scripts/make_stub.sh <out dir>   (an older <cwa checkout> <out dir> form still works)
set -eu
out="${2:-$1}"
here="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "$out/cps/services"
: > "$out/cps/services/__init__.py"
printf 'import os\nSTATIC_DIR = os.path.join(os.path.dirname(__file__), "static")\nUSER_AGENT = "Calibre-Web-Automated"\n' > "$out/cps/constants.py"
printf 'from . import constants  # noqa: F401\n' > "$out/cps/__init__.py"
cp "$here/sdk/cps/services/Metadata.py" "$out/cps/services/Metadata.py"
cp "$here/sdk/cps/logger.py" "$here/sdk/cps/isoLanguages.py" "$out/cps/"
cp "$here/sdk/cps/services/bookshop_metadata.py" "$here/sdk/cps/services/provider_settings.py" "$out/cps/services/"
