#!/usr/bin/env python3
"""Build against the reviewed vendored Store source, including fork asset tests."""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def main():
    root = Path(__file__).resolve().parent.parent
    project = root / "StoreHelper"
    vendor = project / "ipatool"
    go = os.environ.get("PASTEL_GO", "go")
    arguments = sys.argv[1:]
    upstream = arguments[:1] == ["--upstream"]
    if upstream:
        arguments.pop(0)
    if not arguments or arguments[0] not in {"build", "test", "run", "vet"}:
        sys.exit("Usage: StoreHelperGo.py [--upstream] <build|test|run|vet> [Go arguments]")

    module = json.loads(subprocess.check_output(
        [go, "list", "-mod=readonly", "-m", "-json", "github.com/majd/ipatool/v2"],
        cwd=project, text=True,
    ))
    manifest = json.loads((project / "upstream.json").read_text())
    if (module["Version"] != manifest["version"] or Path(module["Dir"]).resolve() != vendor
            or manifest["revision"] != "3b02b4c55576562f2a55284cda9db9a4411d3067"):
        sys.exit("Review the vendored Store source and asset tests before changing the pin.")
    assets = vendor / "internal/sap/assets"
    expected = "26651bdfe5432fe9a49d293a5d7ba9e676c572cd032c5e239c9e72454d688ae7"
    if hashlib.sha256((assets / "http_range.go").read_bytes()).hexdigest() != expected:
        sys.exit("The pinned public asset request implementation has changed.")

    if upstream and arguments[0] == "test":
        with tempfile.TemporaryDirectory(prefix="panghu-store-tests-") as directory:
            overlay = Path(directory) / "overlay.json"
            overlay.write_text(json.dumps({"Replace": {
                str(assets / "panghu_http_range_test.go"): str(root / "Scripts/Tests/StoreAssetsTests.go"),
            }}))
            return subprocess.call([go, "test", f"-overlay={overlay}", *arguments[1:]], cwd=vendor)
    return subprocess.call([go, *arguments], cwd=vendor if upstream else project)


if __name__ == "__main__":
    sys.exit(main())
