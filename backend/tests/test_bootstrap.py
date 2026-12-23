"""Clean-database bootstrap regression tests without shared credentials."""
import os
from pathlib import Path
import secrets
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

BACKEND = Path(__file__).resolve().parent.parent


class BootstrapTest(unittest.TestCase):
    def test_explicit_admin_only_idempotent_and_never_overwrites(self):
        with TemporaryDirectory() as scratch:
            db = Path(scratch) / "review.sqlite"
            password = secrets.token_urlsafe(32) + "aA1!"
            env = {
                **os.environ,
                "DATABASE_URL": f"sqlite+aiosqlite:///{db.as_posix()}",
                "SECRET_KEY": secrets.token_urlsafe(48),
                "FINOMALY_BOOTSTRAP_PASSWORD": password,
                "ENVIRONMENT": "development",
                "DEBUG": "false",
            }
            cmd = [
                sys.executable, "scripts/init_db.py", "--username", "reviewer",
                "--email", "reviewer@example.com",
            ]
            def run_bootstrap(args):
                result = subprocess.run(
                    args, cwd=BACKEND, env=env, capture_output=True, text=True, timeout=25,
                )
                self.assertFalse(password in result.stdout or password in result.stderr)
                return result

            first = run_bootstrap(cmd)
            self.assertEqual(first.returncode, 0, first.stderr)
            with sqlite3.connect(db) as c:
                users = c.execute("SELECT username, email, hashed_password FROM users").fetchall()
            self.assertEqual(len(users), 1)
            self.assertEqual(users[0][:2], ("reviewer", "reviewer@example.com"))
            self.assertNotEqual(users[0][2], password)

            second = run_bootstrap(cmd)
            self.assertEqual(second.returncode, 0, second.stderr)
            self.assertIn("no changes made", second.stdout)
            conflict = run_bootstrap([*cmd[:-1], "different@example.com"])
            self.assertEqual(conflict.returncode, 2)
            with sqlite3.connect(db) as c:
                self.assertEqual(c.execute("SELECT username, email, hashed_password FROM users").fetchall(), users)
