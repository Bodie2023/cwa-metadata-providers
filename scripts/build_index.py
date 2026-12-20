#!/usr/bin/env python3
"""Validate every provider folder and write index.json.

    python scripts/build_index.py --commit <sha> [--check]

For each providers/<id>/: meta.json must be valid, provider.py must import (with the
`cps` stub on PYTHONPATH) and define exactly one Metadata subclass whose __id__ is <id>.
The index points at provider.py at <commit>, with its sha256. --check validates only.
"""

import argparse
import hashlib
import importlib.util
import inspect
import json
import os
import re
import sys

REPO = os.environ.get("GITHUB_REPOSITORY", "crocodilestick/cwa-metadata-providers")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ID_RE = re.compile(r"^[a-z][a-z0-9_]{1,39}$")
REQUIRED = {"name": str, "description": str, "version": str, "author": str}
# Third-party packages every CWA install has, plus CWA itself.
ALLOWED_IMPORTS = {"requests", "urllib3", "lxml", "bs4", "dateutil", "html2text", "markdown2", "babel", "flask_babel",
                   "chardet", "cchardet", "cps"}
# The only CWA modules a provider may import: the rest of CWA can change without notice.
ALLOWED_CPS = {"cps", "cps.logger", "cps.constants", "cps.isoLanguages", "cps.services.Metadata",
               "cps.services.bookshop_metadata"}


def stdlib_names():
    return set(getattr(sys, "stdlib_module_names", ()))


def check_imports(path, errors):
    import ast
    tree = ast.parse(open(path, encoding="utf-8").read())
    allowed = ALLOWED_IMPORTS | stdlib_names() | {"__future__"}
    for node in ast.walk(tree):
        names = []
        if isinstance(node, ast.Import):
            names = [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            names = [node.module]
        if isinstance(node, ast.ImportFrom) and node.module == "cps":
            names = [f"cps.{a.name}" for a in node.names]
        for n in names:
            if n.split(".")[0] == "cps" and n not in ALLOWED_CPS:
                errors.append(f"{path}: imports {n}; providers may only use {', '.join(sorted(ALLOWED_CPS - {'cps'}))}")
                continue
            if n.split(".")[0] not in allowed:
                errors.append(f"{path}: imports {n}, which CWA doesn't ship")


def load_provider(pid, path, errors):
    from cps.services.Metadata import Metadata
    spec = importlib.util.spec_from_file_location(f"provider_{pid}", path)
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
    except Exception as exc:
        errors.append(f"{pid}: provider.py doesn't import: {exc}")
        return
    classes = [o for _, o in inspect.getmembers(module, inspect.isclass)
               if issubclass(o, Metadata) and o is not Metadata and o.__module__ == module.__name__]
    if len(classes) != 1:
        errors.append(f"{pid}: provider.py must define exactly one Metadata subclass (found {len(classes)})")
        return
    if getattr(classes[0], "__id__", None) != pid:
        errors.append(f"{pid}: __id__ must be '{pid}' (the folder name)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--commit", default="main")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    errors, entries = [], []
    base = os.path.join(ROOT, "providers")
    for pid in sorted(os.listdir(base)):
        folder = os.path.join(base, pid)
        if not os.path.isdir(folder):
            continue
        if not ID_RE.match(pid):
            errors.append(f"{pid}: folder name must be lowercase letters, digits or _ (2-40 chars)")
            continue
        provider = os.path.join(folder, "provider.py")
        try:
            meta = json.load(open(os.path.join(folder, "meta.json"), encoding="utf-8"))
        except (OSError, ValueError) as exc:
            errors.append(f"{pid}: meta.json: {exc}")
            continue
        for key, kind in REQUIRED.items():
            if not isinstance(meta.get(key), kind) or not meta.get(key):
                errors.append(f"{pid}: meta.json needs '{key}'")
        if not os.path.isfile(provider):
            errors.append(f"{pid}: provider.py is missing")
            continue
        check_imports(provider, errors)
        load_provider(pid, provider, errors)
        if meta.get("listed", True) is False:
            continue
        data = open(provider, "rb").read()
        entries.append({
            "id": pid, "name": meta["name"], "description": meta.get("description", ""),
            "languages": meta.get("languages", []), "regions": meta.get("regions", []),
            "author": meta.get("author", ""), "homepage": meta.get("homepage", ""),
            "version": meta["version"], "api_version": int(meta.get("api_version", 1)),
            "min_cwa": meta.get("min_cwa", "5.0.0"),
            "url": f"https://raw.githubusercontent.com/{REPO}/{args.commit}/providers/{pid}/provider.py",
            "sha256": hashlib.sha256(data).hexdigest(),
            "broken": bool(meta.get("broken", False)), "broken_reason": meta.get("broken_reason", ""),
            "retired": meta.get("retired", ""),
        })
    if errors:
        print("\n".join(errors), file=sys.stderr)
        sys.exit(1)
    if not args.check:
        with open(os.path.join(ROOT, "index.json"), "w", encoding="utf-8") as fh:
            json.dump({"schema": 1, "providers": entries}, fh, indent=2, ensure_ascii=False)
            fh.write("\n")
    print(f"{len(entries)} providers ok")


if __name__ == "__main__":
    main()
