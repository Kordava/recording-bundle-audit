"""Check individual recording bundle members against SHA-256 sidecars."""
import argparse
import hashlib
import json
import re
from pathlib import Path


def verdict(root, name):
    """Classify one declared recording part without masking other verdicts."""
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]*", name):
        return "invalid-name"
    content, checksum = root / name, root / (name + ".sha256")
    if content.is_symlink() or checksum.is_symlink():
        return "invalid-link"
    if not content.is_file():
        return "missing-file"
    if not checksum.is_file():
        return "missing-checksum"
    expected = checksum.read_text(encoding="ascii").strip().lower()
    if not re.fullmatch(r"[a-f0-9]{64}", expected):
        return "invalid-checksum"
    with content.open("rb") as stream:
        return "ok" if hashlib.file_digest(stream, "sha256").hexdigest() == expected else "mismatch"


def main():
    """Print per-part results for a recording directory."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    root = parser.parse_args().folder
    try:
        names = json.loads((root / "manifest.json").read_text(encoding="utf-8"))["parts"]
        results = []
        for name in names:
            try:
                status = verdict(root, name)
            except UnicodeError:
                status = "invalid-checksum"
            except OSError:
                status = "unreadable"
            results.append({"name": name, "status": status})
        print(json.dumps(results))
        return 0 if all(row["status"] == "ok" for row in results) else 1
    except (ValueError, TypeError, KeyError, OSError) as error:
        parser.exit(2, f"{error}\n")
