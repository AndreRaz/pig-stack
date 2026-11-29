#!/usr/bin/env python3
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import generate_registry
import install
import validate_pig_stack


class PigStackVerificationTests(unittest.TestCase):
    def test_validate_repo_passes(self) -> None:
        errors = validate_pig_stack.validate(ROOT)
        self.assertEqual(errors, [])

    def test_registry_is_up_to_date(self) -> None:
        rendered = generate_registry.render_registry(ROOT)
        registry_path = ROOT / "skills" / "REGISTRY.md"
        self.assertTrue(registry_path.exists())
        self.assertEqual(registry_path.read_text(encoding="utf-8"), rendered)

    def test_validator_rejects_broken_link_and_comment(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp) / "pig-stack"
            install.install_target(ROOT, tmp_root, "copy", dry_run=False)
            broken_doc = tmp_root / "docs" / "broken.md"
            broken_doc.write_text("[missing](../nope.md)\n", encoding="utf-8")
            bad_script = tmp_root / "scripts" / "bad.py"
            bad_script.write_text("# banned comment\nprint('ok')\n", encoding="utf-8")

            errors = validate_pig_stack.validate(tmp_root)
            self.assertTrue(any("broken link target" in e for e in errors))
            self.assertTrue(any("banned comment line" in e for e in errors))

    def test_validator_rejects_token_cap_collision_and_bad_routes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp) / "pig-stack"
            install.install_target(ROOT, tmp_root, "copy", dry_run=False)

            swarm_dir = tmp_root / "skills" / "swarm"
            swarm_dir.mkdir(parents=True)
            oversized_body = " ".join(["x" * 20] * 220)
            (swarm_dir / "SKILL.md").write_text(
                "---\n"
                "name: swarm\n"
                'description: "Trigger: swarm. Colliding oversized skill."\n'
                "license: MIT\n"
                "metadata:\n"
                "  author: pig-stack\n"
                "---\n\n"
                "## Activation Contract\n\nLoad.\n\n"
                "## Hard Rules\n\n"
                f"{oversized_body}\n\n"
                "## Decision Gates\n\n| A | B |\n|---|---|\n| 1 | 2 |\n\n"
                "## Execution Steps\n\n1. Run `/missing-skill`.\n\n"
                "## Output Contract\n\nReturn ok.\n",
                encoding="utf-8",
            )

            pig_mode_md = tmp_root / "skills" / "pig-mode" / "SKILL.md"
            pig_mode_md.write_text(
                pig_mode_md.read_text(encoding="utf-8") + "\nRun `arena` immediately.\n",
                encoding="utf-8",
            )

            errors = validate_pig_stack.validate(tmp_root)
            self.assertTrue(any("collides with a built-in runtime skill" in e for e in errors))
            self.assertTrue(any("1000-token cap" in e for e in errors))
            self.assertTrue(any("unknown skill reference '/missing-skill'" in e for e in errors))
            self.assertTrue(any("auto-route to model-disabled skill 'arena'" in e for e in errors))

    def test_validator_comment_tokenizer_registry_and_dashes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp) / "pig-stack"
            install.install_target(ROOT, tmp_root, "copy", dry_run=False)

            inline_py = tmp_root / "scripts" / "inline_bad.py"
            inline_py.write_text("value = 1  # inline comment\n", encoding="utf-8")
            str_py = tmp_root / "scripts" / "string_ok.py"
            str_py.write_text('TEXT = """\n# markdown heading inside string\n"""\n', encoding="utf-8")

            reg_path = tmp_root / "skills" / "REGISTRY.md"
            reg_path.write_text("# stale registry\n", encoding="utf-8")

            ref_path = tmp_root / "skills" / "pig-mode" / "references" / "principles.md"
            ref_path.write_text(
                ref_path.read_text(encoding="utf-8") + "\nUse `pig-swarm` immediately — now.\n",
                encoding="utf-8",
            )

            errors = validate_pig_stack.validate(tmp_root)
            self.assertTrue(any("inline_bad.py:1: banned comment line" in e for e in errors))
            self.assertFalse(any("string_ok.py" in e for e in errors))
            self.assertTrue(any("skills/REGISTRY.md is out of date" in e for e in errors))
            self.assertTrue(any("auto-route to model-disabled skill 'pig-swarm'" in e for e in errors))
            self.assertTrue(any("banned em/en dash violates unslop" in e for e in errors))

    def test_validator_rejects_claude_runtime_gaps(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp) / "pig-stack"
            install.install_target(ROOT, tmp_root, "copy", dry_run=False)

            explorer = tmp_root / "agents" / "pig-explorer.md"
            explorer.write_text(
                explorer.read_text(encoding="utf-8").replace("disallowedTools: Edit, Write, NotebookEdit\n", ""),
                encoding="utf-8",
            )
            manifest = tmp_root / ".claude-plugin" / "plugin.json"
            data = json.loads(manifest.read_text(encoding="utf-8"))
            data["agents"] = "./agents/"
            data["hooks"] = "./hooks/missing.json"
            manifest.write_text(json.dumps(data), encoding="utf-8")

            errors = validate_pig_stack.validate(tmp_root)
            self.assertTrue(any("agents/pig-explorer.md: readonly agent must set disallowedTools" in e for e in errors))
            self.assertTrue(any("agents must list .md files" in e for e in errors))
            self.assertTrue(any("missing hooks target ./hooks/missing.json" in e for e in errors))

    def test_claude_session_hook_injects_core_rules(self) -> None:
        data = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
        hooks = json.loads((ROOT / data["hooks"]).read_text(encoding="utf-8"))
        command = hooks["hooks"]["SessionStart"][0]["hooks"][0]["command"]
        result = subprocess.run(
            ["bash", "-c", command],
            env={"CLAUDE_PLUGIN_ROOT": str(ROOT), "PATH": "/usr/bin:/bin"},
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertEqual(
            result.stdout,
            f"pig-stack root: {ROOT}\n\n" + (ROOT / "rules" / "AGENTS.md").read_text(encoding="utf-8"),
        )

    def test_validator_rejects_bare_repo_file_reference(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp) / "pig-stack"
            install.install_target(ROOT, tmp_root, "copy", dry_run=False)
            how_md = tmp_root / "skills" / "how" / "SKILL.md"
            how_md.write_text(
                how_md.read_text(encoding="utf-8") + "\nSee `odd-protocol.md` and `.pig-stack/models.md`.\n",
                encoding="utf-8",
            )

            errors = validate_pig_stack.validate(tmp_root)
            self.assertTrue(any("skills/how/SKILL.md: unresolved file reference 'odd-protocol.md'" in e for e in errors))
            self.assertFalse(any("models.md" in e for e in errors))

    def test_validator_requires_adjacent_opt_in_marker(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp) / "pig-stack"
            install.install_target(ROOT, tmp_root, "copy", dry_run=False)
            feature = tmp_root / "skills" / "pig-mode" / "playbooks" / "feature.md"
            feature.write_text(
                feature.read_text(encoding="utf-8")
                + "\nRun `arena` now and never suggest alternatives.\nSuggest `/arena` (opt-in) when stuck.\n",
                encoding="utf-8",
            )

            errors = validate_pig_stack.validate(tmp_root)
            route_errors = [e for e in errors if "feature.md" in e and "model-disabled skill 'arena'" in e]
            self.assertEqual(len(route_errors), 1)

    def test_base_ref_script_resolves_merge_base_or_head(self) -> None:
        script = ROOT / "scripts" / "base_ref.sh"
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)

            def git(*args: str) -> str:
                return subprocess.run(
                    ["git", "-c", "user.name=t", "-c", "user.email=t@t", *args],
                    cwd=repo, capture_output=True, text=True, check=True,
                ).stdout.strip()

            git("init", "-q", "-b", "trunk")
            git("commit", "-q", "--allow-empty", "-m", "one")
            head = git("rev-parse", "HEAD")
            only_head = subprocess.run(["bash", str(script)], cwd=repo, capture_output=True, text=True, check=True)
            self.assertEqual(only_head.stdout.strip(), head)

            git("branch", "main")
            git("checkout", "-q", "-b", "feature")
            git("commit", "-q", "--allow-empty", "-m", "two")
            on_feature = subprocess.run(["bash", str(script)], cwd=repo, capture_output=True, text=True, check=True)
            self.assertEqual(on_feature.stdout.strip(), head)

    def test_validator_enforces_models_config_roles(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp) / "pig-stack"
            install.install_target(ROOT, tmp_root, "copy", dry_run=False)
            doc = tmp_root / "docs" / "runtimes" / "multi-runtime.md"
            doc.write_text(
                doc.read_text(encoding="utf-8").replace("| pig-explorer | inherit-parent |", "| pig-scout | inherit-parent |"),
                encoding="utf-8",
            )
            arena = tmp_root / "skills" / "arena" / "SKILL.md"
            arena.write_text(
                arena.read_text(encoding="utf-8").replace("sets `arena runners`", "sets `arena judges`"),
                encoding="utf-8",
            )

            errors = validate_pig_stack.validate(tmp_root)
            self.assertTrue(any("models.md format example: unknown role 'pig-scout'" in e for e in errors))
            self.assertTrue(any("models.md format example: missing role 'pig-explorer'" in e for e in errors))
            self.assertTrue(any("skills/arena/SKILL.md: unknown .pig-stack/models.md role 'arena judges'" in e for e in errors))

    def test_installer_supports_symlink_and_copy_modes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            fake_home = Path(tmp) / "home"
            fake_home.mkdir()

            rc_link = install.main(
                ["--target", "cursor", "--mode", "symlink", "--home", str(fake_home), "--source", str(ROOT)]
            )
            self.assertEqual(rc_link, 0)
            cursor_dest = fake_home / ".cursor" / "plugins" / "pig-stack"
            self.assertTrue(cursor_dest.is_symlink())
            self.assertEqual(cursor_dest.resolve(), ROOT)

            for _ in range(2):
                rc_copy = install.main(
                    ["--target", "codex", "--mode", "copy", "--home", str(fake_home), "--source", str(ROOT)]
                )
                self.assertEqual(rc_copy, 0)
            codex_dest = fake_home / ".codex" / "skills" / "pig-stack"
            self.assertTrue((codex_dest / "skills" / "pig-mode" / "SKILL.md").exists())
            self.assertNotIn("claude", install.RUNTIME_TARGETS)

    def test_installer_refuses_to_replace_foreign_directory(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            fake_home = Path(tmp) / "home"
            foreign = fake_home / ".cursor" / "plugins" / "pig-stack"
            foreign.mkdir(parents=True)
            (foreign / "notes.txt").write_text("mine\n", encoding="utf-8")
            argv = ["--target", "cursor", "--home", str(fake_home), "--source", str(ROOT)]

            self.assertEqual(install.main(argv), 1)
            self.assertEqual((foreign / "notes.txt").read_text(encoding="utf-8"), "mine\n")

            self.assertEqual(install.main([*argv, "--force"]), 0)
            self.assertTrue(foreign.is_symlink())

    def test_claude_marketplace_lists_this_plugin(self) -> None:
        data = json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
        self.assertEqual([p["name"] for p in data["plugins"]], ["pig-stack"])
        self.assertEqual(data["plugins"][0]["source"], "./")

    def test_decision_log_helper_sanitizes_formula_and_tabs(self) -> None:
        log_sh = ROOT / "skills" / "show-me-your-work" / "scripts" / "log.sh"
        with tempfile.TemporaryDirectory() as tmp:
            tsv_path = Path(tmp) / "decisions.tsv"
            subprocess.run(
                [
                    "bash",
                    str(log_sh),
                    str(tsv_path),
                    "frame",
                    "=SUM(1,2)\ttabbed",
                    "+formula",
                    "commit\nabc",
                    "tests green",
                ],
                check=True,
            )
            lines = tsv_path.read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(lines), 2)
            fields = lines[1].split("\t")
            self.assertEqual(len(fields), 6)
            self.assertEqual(fields[2], "'=SUM(1,2) tabbed")
            self.assertEqual(fields[3], "'+formula")
            self.assertEqual(fields[4], "commit abc")


if __name__ == "__main__":
    unittest.main()
