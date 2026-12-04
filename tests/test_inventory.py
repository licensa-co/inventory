"""Tests for inventory.py. Standard library only: python3 -m unittest -v"""
import ast
import io
import json
import os
import socket
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "..", "inventory.py")
sys.path.insert(0, os.path.join(HERE, ".."))
import inventory  # noqa: E402

ALLOWED_IMPORTS = {"json", "os", "stat", "sys", "time"}
SECRET = "AKIAEXAMPLESECRET1234"


def source():
    with open(SCRIPT, encoding="utf-8") as f:
        return f.read()


def write(root, rel, data):
    path = os.path.join(root, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    mode = "wb" if isinstance(data, bytes) else "w"
    with open(path, mode) as f:
        f.write(data)
    return path


class Fixture(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        r = self.root = os.path.realpath(self.tmp.name)
        write(r, "src/main/BillingEngine.java", "class BillingEngine {\n  void run() {}\n}\n")
        write(r, "src/app.ts", "export const k = '%s';\n" % SECRET)
        write(r, "tests/test_billing.py", "def test_a():\n    assert True\n")
        write(r, "db/schema.sql", "create table customer_secret_table(id int);")
        write(r, "pom.xml", "<project/>\n")
        write(r, "node_modules/lib/index.js", "x\n" * 50)
        write(r, ".env", "API_KEY=%s\n" % SECRET)
        write(r, "assets/logo.png", b"\x89PNG\0\0data")
        write(r, "src/blob.js", b"abc\0def\n")
        os.symlink("/etc", os.path.join(r, "link_to_etc"))

    def tearDown(self):
        self.tmp.cleanup()

    def run_cli(self, *args):
        p = subprocess.run([sys.executable, "-I", "-S", SCRIPT, *args], capture_output=True, text=True)
        return p.returncode, p.stdout


class TestCounts(Fixture):
    def test_counts_per_language(self):
        rep = inventory.scan(self.root)
        self.assertEqual(rep["schema"], "licensa.inventory.v1")
        self.assertEqual(rep["status"], "complete")
        self.assertEqual(rep["languages"]["java"], {"files": 1, "lines": 3})
        self.assertEqual(rep["languages"]["sql"], {"files": 1, "lines": 1})
        self.assertEqual(rep["languages"]["python"], {"files": 1, "lines": 2})
        self.assertEqual(rep["test_candidates"]["files"], 1)
        self.assertEqual(rep["build_files"], {"maven": 1})

    def test_skips(self):
        sk = inventory.scan(self.root)["skipped"]
        self.assertEqual(sk["excluded_dirs"], 1)     # node_modules
        self.assertEqual(sk["hidden"], 1)            # .env
        self.assertEqual(sk["links_or_special"], 1)  # symlink
        self.assertEqual(sk["binary"], 1)            # src/blob.js
        self.assertEqual(sk["other_files"], 1)       # logo.png


class TestPrivacy(Fixture):
    def test_output_has_no_names_paths_or_content(self):
        code, out = self.run_cli(self.root)
        self.assertEqual(code, 0)
        for leak in (SECRET, "BillingEngine", "customer_secret_table", "test_billing",
                     "src/main", self.root, "API_KEY", "logo"):
            self.assertNotIn(leak, out)
        json.loads(out)

    def test_only_allowed_imports(self):
        tree = ast.parse(source())
        found = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                found |= {a.name.split(".")[0] for a in node.names}
            elif isinstance(node, ast.ImportFrom):
                found.add((node.module or "").split(".")[0])
        self.assertLessEqual(found, ALLOWED_IMPORTS)

    def test_no_process_or_dynamic_code(self):
        src = source()
        for word in ("subprocess", "os.system", "popen", "exec(", "eval(", "__import__", "socket", "urllib"):
            self.assertNotIn(word, src)

    def test_no_network_during_scan(self):
        real = socket.socket

        def blocked(*a, **k):
            raise AssertionError("network access attempted")
        socket.socket = blocked
        try:
            with redirect_stdout(io.StringIO()):
                inventory.main(["inventory.py", self.root])
        finally:
            socket.socket = real


class TestErrors(unittest.TestCase):
    def test_relative_path_refused(self):
        p = subprocess.run([sys.executable, "-I", "-S", SCRIPT, "relative/path"], capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)
        self.assertEqual(json.loads(p.stdout)["error"], "absolute_directory_path_required")

    def test_help(self):
        p = subprocess.run([sys.executable, "-I", "-S", SCRIPT, "--help"], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0)
        self.assertIn("What it does NOT do", p.stdout)


if __name__ == "__main__":
    unittest.main()
