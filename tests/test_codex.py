"""Offline contract, local Git, packaging and staging checks. Never contacts GitHub."""
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "codex"))
import builder as b


class Tests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.folder = self.root / "bundle"
        shutil.copytree(REPO / "roles/3d-print-designer", self.folder)

    def test_readiness_and_revision(self):
        self.assertEqual(b.validate(self.folder), [str(i) for i in range(1, 14)])
        (self.folder / "kb/04-fit.md").unlink()
        with self.assertRaisesRegex(ValueError, "04-fit"):
            b.validate(self.folder)

    def test_publish_guard(self):
        for repo, branch in (("../demo","demo"), ("good/demo","main"), ("good/demo","-u")):
            with self.assertRaises(ValueError):
                b.publish(self.folder, "role", repo, branch)

    def test_git_local_fixture(self):
        def git(*argv):
            return subprocess.check_output(["git", *argv], cwd=self.root, text=True, encoding="utf8").strip()
        git("init", "-q", "-b", "main", "fixture")
        (self.root / "fixture/README.md").write_text("Existing\n", encoding="utf8")
        git("-C", "fixture", "add", "README.md")
        author = {"GIT_AUTHOR_EMAIL":"test@example.invalid", "GIT_AUTHOR_NAME":"Test",
                  "GIT_COMMITTER_EMAIL":"test@example.invalid", "GIT_COMMITTER_NAME":"Test",
                  "GIT_ALLOW_PROTOCOL":"file", "GIT_CONFIG_COUNT":"1",
                  "GIT_CONFIG_KEY_0":"url." + (self.root / "fixture").as_uri() + ".insteadOf",
                  "GIT_CONFIG_VALUE_0":"https://github.com/example/fixture.git"}
        with patch.dict(os.environ, author):
            git("-C", "fixture", "commit", "-qm", "Start")
            before = git("-C","fixture","rev-parse","main")
            b.publish(self.folder, "role", "example/fixture", "add-role")
            self.assertEqual(before, git("-C","fixture","rev-parse","main"))
            self.assertIn("3D Print Designer", git("-C","fixture","show","add-role:roles/role/AGENTS.md"))
            self.assertIn("roles/role",git("-C","fixture","show","add-role:README.md"))
            with self.assertRaisesRegex(ValueError, "already exists"):
                b.publish(self.folder, "role", "example/fixture", "add-role")

    def test_export_includes_hidden_skills_and_no_brief(self):
        (self.root / "brief.md").write_text("sensitive")
        path = self.root / "new.zip"
        b.package(self.folder, path, "test")
        with zipfile.ZipFile(path) as z:
            self.assertIsNone(z.testzip())
            self.assertEqual(sum(s.endswith("/SKILL.md") for s in z.namelist()), 8)
            self.assertFalse(any("brief.md" == Path(s).name for s in z.namelist()))
        with self.assertRaises(FileExistsError):
            b.package(self.folder, path, "test")
        (self.folder / ".env").write_text("fake")
        with self.assertRaises(ValueError):
            b.package(self.folder, self.root / "bad.zip", "test")

    def test_write_barriers(self):
        for item in ("../file.md","A:/file.md",r"..\file.md","NUL.md","secrets.pem",
                     ".git/config.md",".codex/config.toml","/absolute.md","a//b.md"):
            dst = self.root / "clean"
            dst.mkdir(exist_ok=True)
            with self.assertRaises(ValueError):
                b.materialize(dst, [dict(path=item, content="demo")])
        b.materialize(dst,[dict(path=".agents/skills/help/SKILL.md",content="good")])
        self.assertEqual(b.read(dst / ".agents/skills/help/SKILL.md"),"good\n")

    def test_approval_and_discard_scope(self):
        sentinel = self.root / ".jd-run"
        sentinel.write_text("test")
        with patch.object(sys, "argv", ["builder","discard",str(self.root),"--confirm"]):
            with self.assertRaises(ValueError):
                b.main()
        self.assertTrue(sentinel.exists())
        with patch.object(sys, "argv", ["builder","publish",str(self.root),"someone/demo","feature"]):
            with self.assertRaises(SystemExit):
                with patch.object(sys, "stderr", io.StringIO()):
                    b.main()

    def test_cli_generator(self):
        home = self.root / "staging"
        result = dict(report="fixture", files=[
            dict(path=p.relative_to(self.folder).as_posix(), content=b.read(p))
            for p in b.files(self.folder) if p.suffix in {".md", ".py", ".toml", ".json"}])
        with patch.object(b, "ask", return_value=json.dumps(result)), patch.object(b, "HOME", home):
            b.build("Model shop", "new role")
            run = next(home.iterdir())
            self.assertTrue((run / "bundle/AGENTS.md").exists())
            with patch.object(sys, "argv", ["builder","discard",str(run),"--confirm"]):
                b.main()
            self.assertFalse(run.exists())


if __name__ == "__main__":
    unittest.main()
