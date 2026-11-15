import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import desk


class WorkspaceTests(unittest.TestCase):
    def test_default_config_is_valid(self):
        self.assertEqual(desk.validate_config(copy.deepcopy(desk.DEFAULT)), [])

    def test_rejects_invalid_provider_and_palette(self):
        config = copy.deepcopy(desk.DEFAULT)
        config["appearance"]["preset"] = "neon"
        config["ai"]["provider"] = "unknown"
        errors = " ".join(desk.validate_config(config))
        self.assertIn("appearance.preset", errors)
        self.assertIn("ai.provider", errors)

    def test_rejects_malformed_config_sections(self):
        self.assertIn("Configuration root", desk.validate_config([])[0])
        config = copy.deepcopy(desk.DEFAULT)
        config["fresh"] = []
        self.assertIn("fresh must be an object", " ".join(desk.validate_config(config)))

    def test_theme_uses_named_palette_and_custom_accent(self):
        config = copy.deepcopy(desk.DEFAULT)
        config["appearance"]["preset"] = "deep-blue"
        config["appearance"]["accent"] = "#123456"
        theme = desk._theme(config)
        self.assertEqual(theme["editor"]["cursor"], [18, 52, 86])
        self.assertEqual(theme["editor"]["bg"], desk._rgb(desk.PALETTES["deep-blue"]["background"]))
        self.assertIn("file_icons", theme)
        self.assertIn("nerd_font", theme["chrome"])

    def test_safe_slug(self):
        self.assertEqual(desk._safe_slug("Library After Dark"), "library-after-dark")
        self.assertEqual(desk._safe_slug("!!!"), "workspace-theme")

    def test_jsonc_parser_preserves_comment_tokens_inside_strings(self):
        raw = '{\n // comment\n "url": "https://example.test/a//b", /* block */ "items": [1, 2,],\n}'
        self.assertEqual(desk._parse_jsonc(raw), {"url": "https://example.test/a//b", "items": [1, 2]})

    def test_jsonc_rejects_unterminated_block_comment(self):
        with self.assertRaisesRegex(ValueError, "unterminated"):
            desk._parse_jsonc('{ /* not closed ')

    def test_provider_defaults_to_opencode(self):
        name, provider = desk._provider(copy.deepcopy(desk.DEFAULT))
        self.assertEqual(name, "opencode")
        self.assertEqual(provider["ask_args"], ["run"])

    def test_persona_prompt_uses_assistant_identity(self):
        config = copy.deepcopy(desk.DEFAULT)
        config["profile"]["assistant_name"] = "Iris"
        prompt = desk._persona_prompt(config, "Review the tests")
        self.assertIn("You are Iris", prompt)
        self.assertIn("Review the tests", prompt)

    def test_shell_block_is_marked_and_reversible(self):
        block = desk._shell_block()
        self.assertIn("# >>> my-coustume-editor-setup >>>", block)
        self.assertIn("# <<< my-coustume-editor-setup <<<", block)
        self.assertIn("WORKSPACE_PROMPT", block)

    def test_parser_supports_ask_voice_and_theme_commands(self):
        parser = desk.build_parser()
        self.assertEqual(parser.parse_args(["ask", "hello"]).command, "ask")
        self.assertEqual(parser.parse_args(["speak", "hello"]).command, "speak")
        self.assertEqual(parser.parse_args(["theme", "--preset", "graphite"]).preset, "graphite")

    def test_merge_keeps_unknown_user_settings(self):
        merged = desk._merge(desk.DEFAULT, {"profile": {"assistant_name": "Iris"}, "custom": {"enabled": True}})
        self.assertEqual(merged["profile"]["assistant_name"], "Iris")
        self.assertEqual(merged["custom"], {"enabled": True})

    def test_fresh_apply_preserves_existing_jsonc_settings(self):
        with tempfile.TemporaryDirectory() as directory:
            fresh_home = Path(directory) / "fresh"
            fresh_home.mkdir()
            config_path = fresh_home / "config.json"
            config_path.write_text('{\n  // user comment\n  "version": 1,\n  "custom_setting": true,\n  "editor": {"tab_size": 2}\n}\n', encoding="utf-8")
            config = copy.deepcopy(desk.DEFAULT)
            with patch.object(desk, "FRESH_HOME", fresh_home), patch.object(desk, "_font_installed", return_value=False):
                written_config, theme_path = desk._apply_fresh(config)
            persisted = json.loads(written_config.read_text(encoding="utf-8"))
            theme = json.loads(theme_path.read_text(encoding="utf-8"))
            self.assertTrue(persisted["custom_setting"])
            self.assertEqual(persisted["editor"]["tab_size"], 4)
            self.assertEqual(theme["name"], config["profile"]["workspace_name"])

    def test_shell_install_is_idempotent_and_preserves_unrelated_lines(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            zshrc = home / ".zshrc"
            zshrc.write_text("# Keep my own aliases\nalias ll='ls -la'\n", encoding="utf-8")
            with patch.object(Path, "home", return_value=home):
                desk._install_shell()
                desk._install_shell()
            contents = zshrc.read_text(encoding="utf-8")
            self.assertIn("alias ll='ls -la'", contents)
            self.assertEqual(contents.count("# >>> my-coustume-editor-setup >>>"), 1)
            self.assertEqual(contents.count("# <<< my-coustume-editor-setup <<<"), 1)
            self.assertTrue(list(home.glob(".zshrc.backup-*")))

    def test_opencode_persona_replaces_only_its_own_block(self):
        with tempfile.TemporaryDirectory() as directory:
            config_home = Path(directory)
            target = config_home / "opencode" / "AGENTS.md"
            target.parent.mkdir(parents=True)
            target.write_text("# Existing rules\n\nKeep these.\n", encoding="utf-8")
            config = copy.deepcopy(desk.DEFAULT)
            config["profile"]["assistant_name"] = "Iris"
            with patch.object(desk, "CONFIG_HOME", config_home):
                path = desk._install_opencode_persona(config)
                config["profile"]["assistant_name"] = "Morgan"
                desk._install_opencode_persona(config)
            revised = path.read_text(encoding="utf-8")
            self.assertIn("Keep these.", revised)
            self.assertIn("Assistant profile: Morgan", revised)
            self.assertNotIn("Assistant profile: Iris", revised)
            self.assertTrue(list(target.parent.glob("AGENTS.md.backup-*")))


if __name__ == "__main__":
    unittest.main(verbosity=2)
