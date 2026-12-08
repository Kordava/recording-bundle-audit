"""Verify recording-bundle-audit through its installed CLI."""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path



def command(*args, expected=0, input=None, cwd=None):
    """Run the installed command and require the expected exit status."""
    result = subprocess.run(["recording-bundle-audit", *args], input=input, text=True, cwd=cwd,
                            capture_output=True, timeout=12)
    if result.returncode != expected:
        raise AssertionError(f"status {result.returncode}: {result.stderr}")
    return result


class CommandTests(unittest.TestCase):
    """Exercise the external command and its resulting state."""


    def test_independent_verdicts(self):
        """Check complete and degraded bundles and keep every part visible."""
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            names = ["text", "video", "audio"]
            (root / "manifest.json").write_text(json.dumps({"parts": names}))
            for name in names:
                (root / name).write_bytes(b"abc")
                (root / (name + ".sha256")).write_text(
                    "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")
            self.assertEqual(json.loads(command(root).stdout),
                             [{"name": name, "status": "ok"} for name in names])
            (root / "text.sha256").unlink()
            (root / "video").write_bytes(b"def")
            (root / "audio").unlink()
            self.assertEqual(json.loads(command(root, expected=1).stdout), [
                {"name": "text", "status": "missing-checksum"}, {"name": "video", "status": "mismatch"},
                {"name": "audio", "status": "missing-file"}])
        print("Independent verdicts: missing-checksum, mismatch, missing-file.")


if __name__ == "__main__":
    unittest.main()
