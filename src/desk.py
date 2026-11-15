#!/usr/bin/env python3
"""My coustume editor setup — customizable Fresh/zsh coding environment."""
from __future__ import annotations

import argparse
import copy
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

VERSION = "0.3.0"
CONFIG_HOME = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
APP_HOME = CONFIG_HOME / "my-coustume-editor-setup"
CONFIG_FILE = APP_HOME / "config.json"
FRESH_HOME = CONFIG_HOME / "fresh"

PALETTES: dict[str, dict[str, str]] = {
    "library-dark": {
        "background": "#080B12", "surface": "#111823", "surface_active": "#1B2A3D",
        "foreground": "#E5E7EB", "muted": "#8F9CAD", "accent": "#83B7E8",
        "brass": "#C9A76B", "selection": "#21334A", "success": "#7FB69E",
    },
    "deep-blue": {
        "background": "#060D18", "surface": "#0C1B2D", "surface_active": "#15304A",
        "foreground": "#E2ECF7", "muted": "#829CB8", "accent": "#67B6FF",
        "brass": "#D1B477", "selection": "#1B3B5C", "success": "#82C5AE",
    },
    "graphite": {
        "background": "#0B0D10", "surface": "#171A1F", "surface_active": "#262D35",
        "foreground": "#ECEFF3", "muted": "#929AA5", "accent": "#A5C1DB",
        "brass": "#D0B27A", "selection": "#303D4B", "success": "#9BC5A7",
    },
    "paper-amber": {
        "background": "#100F0D", "surface": "#211D17", "surface_active": "#34291C",
        "foreground": "#F1E8D7", "muted": "#B5A78E", "accent": "#D7B57A",
        "brass": "#E0C28E", "selection": "#49371F", "success": "#A5B88A",
    },
}

PROVIDERS: dict[str, dict[str, Any]] = {
    "opencode": {"command": "opencode", "interactive_args": [], "ask_args": ["run"]},
    "claude": {"command": "claude", "interactive_args": [], "ask_args": ["-p"]},
    "codex": {"command": "codex", "interactive_args": [], "ask_args": ["exec"]},
    "gemini": {"command": "gemini", "interactive_args": [], "ask_args": ["-p"]},
    "aider": {"command": "aider", "interactive_args": [], "ask_args": ["--message"]},
}

DEFAULT: dict[str, Any] = {
    "version": 1,
    "profile": {
        "workspace_name": "Library After Dark",
        "assistant_name": "Mori",
        "assistant_personality": "Calm, precise, proactive, and quietly capable. Be warm without being fawning; explain risky actions before taking them.",
        "owner_name": "",
    },
    "appearance": {
        "preset": "library-dark", "accent": "#83B7E8", "brass": "#C9A76B",
        "animation": True, "animation_speed": 0.035, "glyphs": True,
        "nerd_font": True, "ascii_art": True,
    },
    "fresh": {
        "line_numbers": True, "relative_line_numbers": False, "line_wrap": False,
        "tab_size": 4, "indentation_guide": "active", "rainbow_indentation": True,
        "rulers": [100], "show_tab_bar": True, "show_status_bar": True,
    },
    "ai": {"provider": "opencode", "speak_answers": False, "providers": copy.deepcopy(PROVIDERS)},
    "voice": {
        "enabled": True, "engine": "macos-say", "voice": "Alex", "rate": 178,
        "input_enabled": False, "whisper_model": "", "record_seconds": 12,
    },
}


def _merge(base: dict[str, Any], incoming: dict[str, Any]) -> dict[str, Any]:
    result = copy.deepcopy(base)
    for key, value in incoming.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = _merge(result[key], value)
        else:
            result[key] = copy.deepcopy(value)
    return result


def _rgb(value: str) -> list[int]:
    match = re.fullmatch(r"#?([0-9a-fA-F]{6})", str(value))
    if not match:
        raise ValueError(f"Invalid color {value!r}; use a six-digit hex color such as #83B7E8")
    raw = match.group(1)
    return [int(raw[i:i + 2], 16) for i in (0, 2, 4)]


def _safe_slug(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug or "workspace-theme"


def _parse_jsonc(raw: str) -> dict[str, Any]:
    """Parse Fresh JSON-with-comments, preserving comment markers inside strings."""
    out: list[str] = []
    i = 0
    quoted = escaped = False
    while i < len(raw):
        ch = raw[i]
        nxt = raw[i + 1] if i + 1 < len(raw) else ""
        if quoted:
            out.append(ch)
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                quoted = False
            i += 1
        elif ch == '"':
            quoted = True
            out.append(ch)
            i += 1
        elif ch == "/" and nxt == "/":
            i += 2
            while i < len(raw) and raw[i] not in "\r\n":
                i += 1
        elif ch == "/" and nxt == "*":
            end = raw.find("*/", i + 2)
            if end < 0:
                raise ValueError("unterminated block comment")
            i = end + 2
        else:
            out.append(ch)
            i += 1
    clean = "".join(out)
    out = []
    i = 0
    quoted = escaped = False
    while i < len(clean):
        ch = clean[i]
        if quoted:
            out.append(ch)
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                quoted = False
            i += 1
        elif ch == '"':
            quoted = True
            out.append(ch)
            i += 1
        elif ch == ",":
            j = i + 1
            while j < len(clean) and clean[j].isspace():
                j += 1
            if j < len(clean) and clean[j] in "]}":
                i += 1
            else:
                out.append(ch)
                i += 1
        else:
            out.append(ch)
            i += 1
    value = json.loads("".join(out))
    if not isinstance(value, dict):
        raise ValueError("JSON root must be an object")
    return value


def validate_config(config: Any) -> list[str]:
    errors: list[str] = []
    if not isinstance(config, dict):
        return ["Configuration root must be a JSON object."]
    for section in ("profile", "appearance", "fresh", "ai", "voice"):
        if not isinstance(config.get(section), dict):
            errors.append(f"{section} must be an object.")
    if errors:
        return errors
    for key in ("workspace_name", "assistant_name", "assistant_personality"):
        value = config["profile"].get(key)
        if not isinstance(value, str) or not value.strip():
            errors.append(f"profile.{key} must be a non-empty string.")
    appearance = config["appearance"]
    if appearance.get("preset") not in PALETTES:
        errors.append(f"appearance.preset must be one of: {', '.join(PALETTES)}.")
    try:
        _rgb(appearance.get("accent", ""))
    except ValueError:
        errors.append("appearance.accent must be a six-digit hex color.")
    if not isinstance(appearance.get("animation"), bool):
        errors.append("appearance.animation must be boolean.")
    ai = config["ai"]
    if ai.get("provider") not in PROVIDERS:
        errors.append(f"ai.provider must be one of: {', '.join(PROVIDERS)}.")
    providers = ai.get("providers")
    if not isinstance(providers, dict):
        errors.append("ai.providers must be an object.")
    else:
        for name in PROVIDERS:
            spec = providers.get(name)
            if not isinstance(spec, dict) or not isinstance(spec.get("command"), str) or not spec["command"].strip():
                errors.append(f"ai.providers.{name}.command must be configured.")
    voice = config["voice"]
    rate = voice.get("rate")
    if not isinstance(rate, int) or isinstance(rate, bool) or not 80 <= rate <= 400:
        errors.append("voice.rate must be an integer between 80 and 400.")
    if not isinstance(voice.get("enabled"), bool):
        errors.append("voice.enabled must be boolean.")
    fresh = config["fresh"]
    if not isinstance(fresh.get("tab_size"), int) or not 1 <= fresh["tab_size"] <= 8:
        errors.append("fresh.tab_size must be between 1 and 8.")
    return errors


def _load_config() -> dict[str, Any]:
    if not CONFIG_FILE.exists():
        return copy.deepcopy(DEFAULT)
    try:
        parsed = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
        if not isinstance(parsed, dict):
            raise ValueError("root must be an object")
        config = _merge(DEFAULT, parsed)
        errors = validate_config(config)
        if errors:
            raise ValueError("; ".join(errors))
        return config
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        raise SystemExit(f"Could not load {CONFIG_FILE}: {exc}. The original file was not changed.") from exc


def _atomic_write(path: Path, content: str, *, backup: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if backup and path.exists():
        stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        shutil.copy2(path, path.with_name(path.name + f".backup-{stamp}"))
    fd, tmp = tempfile.mkstemp(prefix=".tmp-", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(tmp, 0o600 if path == CONFIG_FILE else 0o644)
        os.replace(tmp, path)
    except Exception:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _save_config(config: dict[str, Any]) -> None:
    errors = validate_config(config)
    if errors:
        raise ValueError("Refusing to save invalid configuration:\n- " + "\n- ".join(errors))
    _atomic_write(CONFIG_FILE, json.dumps(config, indent=2, ensure_ascii=False) + "\n", backup=True)


def _theme(config: dict[str, Any]) -> dict[str, Any]:
    appearance = config["appearance"]
    colors = dict(PALETTES[appearance["preset"]])
    for key in colors:
        if appearance.get(key):
            colors[key] = appearance[key]
    rgb = {key: _rgb(value) for key, value in colors.items()}
    accent, brass = rgb["accent"], rgb["brass"]
    bg, surface, active = rgb["background"], rgb["surface"], rgb["surface_active"]
    fg, muted, selection = rgb["foreground"], rgb["muted"], rgb["selection"]
    return {
        "name": config["profile"]["workspace_name"],
        "extends": "builtin://dark",
        "editor": {
            "bg": bg, "fg": fg, "cursor": accent, "selection_bg": selection,
            "current_line_bg": surface, "line_number_fg": muted, "line_number_bg": bg,
            "gutter_separator_fg": active, "indentation_guide_fg": active,
            "indent_rainbow_1": accent, "indent_rainbow_2": brass,
            "indent_rainbow_3": [150, 170, 196], "indent_rainbow_4": [126, 177, 158],
            "indent_rainbow_5": [190, 150, 125], "indent_rainbow_6": [164, 150, 196],
            "bracket_match_fg": accent,
        },
        "ui": {
            "tab_active_fg": fg, "tab_active_bg": active, "tab_inactive_fg": muted,
            "tab_inactive_bg": bg, "tab_separator_fg": active, "tab_separator_bg": bg,
            "menu_bg": surface, "menu_fg": fg, "menu_active_bg": active,
            "menu_active_fg": fg, "menu_highlight_bg": selection, "menu_highlight_fg": fg,
            "menu_border_fg": active, "status_bar_fg": fg, "status_bar_bg": surface,
            "status_outer_fg": fg, "status_outer_bg": active, "status_inner_fg": fg,
            "status_inner_bg": surface, "status_separator_fg": accent,
            "prompt_fg": fg, "prompt_bg": surface, "prompt_selection_bg": selection,
            "popup_bg": surface, "popup_border_fg": active,
            "file_explorer_bg": bg, "file_explorer_fg": fg,
            "file_explorer_border_fg": active, "file_explorer_border_focused_fg": accent,
            "file_explorer_directory_fg": accent, "file_icon_fg": accent,
            "terminal_bg": bg, "terminal_fg": fg,
        },
        "syntax": {
            "keyword": {"color": accent, "modifier": ["bold"]},
            "string": [126, 177, 158], "comment": {"color": muted, "modifier": ["italic"]},
            "function": accent, "type": [170, 170, 207], "variable": fg,
            "constant": brass, "number": brass, "property": [150, 185, 219],
        },
        "diagnostic": {"error_fg": [226, 140, 140], "warning_fg": brass, "info_fg": accent, "hint_fg": [126, 177, 158]},
        "chrome": {
            "gutter_separator": True, "file_explorer_border": True,
            "tab_separator": "│", "tab_close": "×", "tab_modified": "●",
            "status_bar_separator": "·", "folder_collapsed": "▸", "folder_expanded": "▾",
            "fold_collapsed": "▸", "fold_expanded": "▾", "diagnostic_marker": "●",
            "nerd_font": {
                "tab_cap_left": "\ue0b6", "tab_cap_right": "\ue0b4",
                "status_bar_section_left": "\ue0b4", "status_bar_section_right": "\ue0b6",
                "status_bar_cap_left": "\ue0b6", "status_bar_cap_right": "\ue0b4",
                "folder_collapsed": "\uf07b", "folder_expanded": "\uf07c",
            },
        },
        "file_icons": {
            "by_extension": {
                "py": {"glyph": "\uf1c9", "color": [126, 177, 158]},
                "ts": {"glyph": "\uf1c9", "color": accent},
                "js": {"glyph": "\uf1c9", "color": brass},
                "json": {"glyph": "\uf1c9", "color": [170, 170, 207]},
                "md": {"glyph": "\uf02d", "color": accent},
                "go": {"glyph": "\uf1c9", "color": [126, 177, 158]},
                "toml": {"glyph": "\uf1c9", "color": [170, 170, 207]},
                "sh": {"glyph": "\uf120", "color": accent},
            },
            "default": {"glyph": "\uf15b", "color": muted},
            "folder": {"glyph": "\uf07b", "color": accent},
            "folder_open": {"glyph": "\uf07c", "color": brass},
        },
    }


def _font_installed() -> bool:
    fonts = Path.home() / "Library" / "Fonts"
    return any(fonts.glob("JetBrainsMonoNerdFont*.ttf")) or any(fonts.glob("JetBrainsMonoNerdFont*.otf"))


def _apply_fresh(config: dict[str, Any]) -> tuple[Path, Path]:
    config_path = FRESH_HOME / "config.json"
    theme_dir = FRESH_HOME / "themes"
    theme_path = theme_dir / (_safe_slug(config["profile"]["workspace_name"]) + ".json")
    current: dict[str, Any] = {}
    if config_path.exists():
        try:
            current = _parse_jsonc(config_path.read_text(encoding="utf-8"))
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            raise SystemExit(f"Fresh config could not be parsed safely ({exc}); it was not changed.") from exc
    current["version"] = current.get("version", 1)
    current["theme"] = theme_path.name
    editor = current.setdefault("editor", {})
    if not isinstance(editor, dict):
        raise SystemExit("Fresh editor config is not an object; not changing it.")
    prefs = config["fresh"]
    editor.update({
        "line_numbers": prefs["line_numbers"],
        "relative_line_numbers": prefs["relative_line_numbers"],
        "line_wrap": prefs["line_wrap"], "tab_size": prefs["tab_size"],
        "indentation_guide": prefs["indentation_guide"], "indentation_guide_glyph": "▏",
        "rainbow_indentation": prefs["rainbow_indentation"], "rulers": prefs["rulers"],
        "highlight_current_line": True, "highlight_occurrences": True,
        "syntax_highlighting": True, "show_tab_bar": prefs["show_tab_bar"],
        "show_status_bar": prefs["show_status_bar"],
        "nerd_font_icons": bool(config["appearance"]["nerd_font"] and _font_installed()),
        "set_window_title": True,
    })
    _atomic_write(theme_path, json.dumps(_theme(config), indent=2, ensure_ascii=False) + "\n", backup=True)
    _atomic_write(config_path, json.dumps(current, indent=2, ensure_ascii=False) + "\n", backup=True)
    return config_path, theme_path


def _shell_block() -> str:
    return '''\n# >>> my-coustume-editor-setup >>>\nexport PATH="$HOME/.local/bin:$PATH"\nif [[ -o interactive && "${WORKSPACE_PROMPT:-1}" != "0" ]]; then\n  PROMPT='%F{cyan}╭─%f %F{blue}%n%F{8}@%m%f %F{cyan}%~%f\n%F{blue}╰─›%f '\n  RPROMPT='%F{8}◈ my-coustume-editor-setup%f'\nfi\n# <<< my-coustume-editor-setup <<<\n'''


def _install_shell() -> None:
    zshrc = Path.home() / ".zshrc"
    current = zshrc.read_text(encoding="utf-8") if zshrc.exists() else ""
    start, end = "# >>> my-coustume-editor-setup >>>", "# <<< my-coustume-editor-setup <<<"
    block = _shell_block()
    if start in current and end in current:
        before, tail = current.split(start, 1)
        _, after = tail.split(end, 1)
        updated = before.rstrip() + "\n" + block + after
    else:
        updated = current.rstrip() + "\n" + block
    _atomic_write(zshrc, updated, backup=True)


def _install_opencode_persona(config: dict[str, Any]) -> Path:
    path = CONFIG_HOME / "opencode" / "AGENTS.md"
    start = "<!-- my-coustume-editor-setup:begin -->"
    end = "<!-- my-coustume-editor-setup:end -->"
    profile = config["profile"]
    owner = profile.get("owner_name")
    owner_line = f"The user's preferred name is {owner}. Use it naturally, never excessively." if owner else "Do not guess the user's name."
    block = (
        f"{start}\n## Assistant profile: {profile['assistant_name']}\n\n"
        f"{profile['assistant_personality']}\n\n{owner_line}\n\n"
        "Inspect before editing, explain multi-step changes, ask before destructive or external actions, "
        "run focused checks, and report only what was actually verified.\n" + end
    )
    current = path.read_text(encoding="utf-8") if path.exists() else ""
    if start in current and end in current:
        before, tail = current.split(start, 1)
        _, after = tail.split(end, 1)
        updated = before.rstrip() + "\n\n" + block + after
    else:
        updated = current.rstrip() + ("\n\n" if current.strip() else "") + block + "\n"
    _atomic_write(path, updated, backup=True)
    return path


def _install_all(config: dict[str, Any]) -> int:
    cfg_path, theme_path = _apply_fresh(config)
    _install_shell()
    persona_path = _install_opencode_persona(config)
    print("\n◈ Installation applied")
    print(f"  Fresh config : {cfg_path}")
    print(f"  Fresh theme  : {theme_path}")
    print(f"  Profile      : {config['profile']['workspace_name']}")
    print(f"  Assistant    : {config['profile']['assistant_name']}")
    print(f"  AI provider  : {config['ai']['provider']}")
    print(f"  OpenCode     : {persona_path}")
    if not _font_installed():
        print("  Glyphs       : Unicode fallback active; install JetBrainsMono Nerd Font for full icons")
    print("Restart Terminal or run: source ~/.zshrc")
    return 0


def _prompt(label: str, default: str) -> str:
    answer = input(f"{label} [{default}]: ").strip()
    return answer or default


def _setup_wizard() -> dict[str, Any]:
    print("\n◈ MY COUSTUME EDITOR SETUP / FIRST RUN\n")
    config = copy.deepcopy(DEFAULT)
    config["profile"]["workspace_name"] = _prompt("Workspace / theme name", "Library After Dark")
    config["profile"]["assistant_name"] = _prompt("Assistant name", "Mori")
    config["profile"]["owner_name"] = _prompt("Your preferred name (optional)", "")
    config["appearance"]["accent"] = _prompt("Accent color (#RRGGBB)", "#83B7E8")
    _rgb(config["appearance"]["accent"])
    config["appearance"]["preset"] = _prompt("Palette (library-dark/deep-blue/graphite/paper-amber)", "library-dark")
    if config["appearance"]["preset"] not in PALETTES:
        raise SystemExit("Unknown palette. Run setup again and choose one of the listed palettes.")
    config["ai"]["provider"] = _prompt("AI CLI (opencode/claude/codex/gemini/aider)", "opencode")
    if config["ai"]["provider"] not in PROVIDERS:
        raise SystemExit("Unknown AI provider.")
    errors = validate_config(config)
    if errors:
        raise SystemExit("Invalid setup values: " + "; ".join(errors))
    return config


def cmd_setup(_args: argparse.Namespace) -> int:
    if CONFIG_FILE.exists():
        answer = input(f"A config already exists at {CONFIG_FILE}. Replace it? [y/N]: ").strip().lower()
        if answer != "y":
            print("Setup cancelled; existing config kept.")
            return 0
    APP_HOME.mkdir(parents=True, exist_ok=True)
    _save_config(_setup_wizard())
    return cmd_install(argparse.Namespace())


def cmd_install(_args: argparse.Namespace) -> int:
    config = _load_config()
    if not CONFIG_FILE.exists():
        APP_HOME.mkdir(parents=True, exist_ok=True)
        _save_config(config)
    return _install_all(config)


def _provider(config: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    name = config["ai"]["provider"]
    spec = config["ai"]["providers"][name]
    return name, spec


def _persona_prompt(config: dict[str, Any], user_prompt: str) -> str:
    profile = config["profile"]
    who = f"Address the user as {profile['owner_name']} when natural. " if profile.get("owner_name") else "Do not assume a name for the user. "
    return (
        f"You are {profile['assistant_name']}, the user's personal coding assistant.\n"
        f"PERSONALITY: {profile['assistant_personality']}\n{who}"
        "Work carefully in the current project. Never claim tests or commands succeeded unless verified. "
        "Do not expose secrets.\n\nUSER REQUEST:\n" + user_prompt
    )


def _run_ai(config: dict[str, Any], prompt: str, *, speak: bool = False) -> int:
    name, spec = _provider(config)
    command = str(spec["command"])
    executable = shutil.which(command)
    if not executable:
        print(f"AI provider '{name}' is not installed or not in PATH ({command}).", file=sys.stderr)
        return 127
    args = spec.get("ask_args", [])
    if not isinstance(args, list) or not all(isinstance(item, str) for item in args):
        print(f"Invalid ask_args for provider '{name}'.", file=sys.stderr)
        return 2
    full_prompt = _persona_prompt(config, prompt)
    print(f"\n◈ {name.upper()} · {Path.cwd()}\n")
    chunks: list[str] = []
    try:
        process = subprocess.Popen(
            [executable, *args, full_prompt], cwd=Path.cwd(),
            stdout=subprocess.PIPE, stderr=None, text=True, bufsize=1,
        )
        assert process.stdout is not None
        for line in process.stdout:
            sys.stdout.write(line)
            sys.stdout.flush()
            chunks.append(line)
        code = process.wait()
    except KeyboardInterrupt:
        try:
            process.terminate()
        except (NameError, OSError):
            pass
        print("\nCancelled.")
        return 130
    answer = "".join(chunks).strip()
    if code == 0 and (speak or config["ai"].get("speak_answers")) and answer:
        _speak(config, answer[:7000])
    return code


def cmd_ask(args: argparse.Namespace) -> int:
    config = _load_config()
    prompt = " ".join(args.prompt).strip() or input("What shall I help with? ").strip()
    return _run_ai(config, prompt, speak=args.speak) if prompt else 0


def cmd_code(_args: argparse.Namespace) -> int:
    config = _load_config()
    name, spec = _provider(config)
    command = shutil.which(str(spec["command"]))
    if not command:
        print(f"Install the configured provider CLI first: {spec['command']}", file=sys.stderr)
        return 127
    interactive_args = spec.get("interactive_args", [])
    if not isinstance(interactive_args, list) or not all(isinstance(item, str) for item in interactive_args):
        raise SystemExit("Provider interactive_args must be a list of strings.")
    print(f"◈ Opening {name} in {Path.cwd()}…")
    return subprocess.run([command, *interactive_args], cwd=Path.cwd(), check=False).returncode



def _speak(config: dict[str, Any], message: str) -> int:
    if sys.platform != "darwin" or not shutil.which("say"):
        print("macOS 'say' is unavailable; voice output was skipped.", file=sys.stderr)
        return 1
    voice = str(config["voice"].get("voice", "Alex"))
    rate = int(config["voice"].get("rate", 178))
    return subprocess.run(["say", "-v", voice, "-r", str(rate), message], check=False).returncode


def _available_voices() -> list[str]:
    if sys.platform != "darwin" or not shutil.which("say"):
        return []
    try:
        result = subprocess.run(["say", "-v", "?"], capture_output=True, text=True, timeout=10)
        return [line.split()[0] for line in result.stdout.splitlines() if line.strip()]
    except (OSError, subprocess.SubprocessError):
        return []


def cmd_voices(_args: argparse.Namespace) -> int:
    voices = _available_voices()
    if not voices:
        print("No macOS speech voices detected. The 'say' command is available on macOS.")
        return 1
    print("Available macOS voices:\n" + "\n".join("  " + name for name in voices))
    return 0


def cmd_voice_set(args: argparse.Namespace) -> int:
    config = _load_config()
    config["voice"]["voice"] = args.name
    config["voice"]["enabled"] = True
    _save_config(config)
    print(f"Voice set to {args.name}. Test with: desk speak 'Hello.'")
    return 0

def cmd_speak(args: argparse.Namespace) -> int:
    if sys.platform != "darwin" or not shutil.which("say"):
        print("macOS 'say' is unavailable on this platform.", file=sys.stderr)
        return 1
    config = _load_config()
    message = " ".join(args.text).strip() or input("Text to speak: ").strip()
    if not message:
        return 0
    return subprocess.run(["say", "-v", str(config['voice']['voice']), "-r", str(config['voice']['rate']), message], check=False).returncode


def _open_path(path: Path) -> int:
    if sys.platform == "darwin":
        return subprocess.run(["open", str(path)], check=False).returncode
    if sys.platform.startswith("linux"):
        opener = shutil.which("xdg-open")
        return subprocess.run([opener or "xdg-open", str(path)], check=False).returncode
    print(f"Open manually: {path}")
    return 0


def cmd_library(_args: argparse.Namespace) -> int:
    config = _load_config()
    options = [
        ("PERSONA", "Assistant identity, tone and provider settings", CONFIG_FILE),
        ("FRESH", "Editor colors, glyphs and coding preferences", FRESH_HOME / "config.json"),
        ("THEMES", "Generated Fresh themes", FRESH_HOME / "themes"),
        ("PROJECT", "Current working directory", Path.cwd()),
    ]
    print("\n◈ THE STACKS / AVAILABLE VOLUMES")
    for index, (name, note, path) in enumerate(options, start=1):
        print(f"  [{index}] ║▥║  {name:<12} {note}\n      └─ {path}")
    choice = input("\nChoose volume (1-4, Enter to return): ").strip()
    if not choice:
        return 0
    if not choice.isdigit() or not 1 <= int(choice) <= len(options):
        print("No such volume.")
        return 2
    target = options[int(choice) - 1][2]
    if target.is_dir():
        target.mkdir(parents=True, exist_ok=True)
    else:
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists() and target.name == "config.json":
            _atomic_write(target, json.dumps(config, indent=2) + "\n")
    return _open_path(target)


def cmd_doctor(_args: argparse.Namespace) -> int:
    config = _load_config()
    active_name, active_provider = _provider(config)
    checks = [
        ("Fresh", "fresh", False), ("Python", "python3", True),
        ("Node.js", "node", False), ("Go", "go", False),
        (f"AI ({active_name})", str(active_provider["command"]), False),
    ]
    print("\n◈ MY COUSTUME EDITOR SETUP / QUICK CHECK")
    for label, command, required in checks:
        found = shutil.which(command)
        status = "✓" if found else ("×" if required else "!")
        detail = found or ("required" if required else "optional / not detected")
        print(f"  {status} {label:<12} {detail}")
    print(f"  {'✓' if CONFIG_FILE.exists() else '!'} Config       {CONFIG_FILE}")
    print(f"  {'✓' if _font_installed() else '!'} Nerd Font    {'installed' if _font_installed() else 'Unicode fallback active'}")
    if sys.platform == "darwin":
        print(f"  {'✓' if shutil.which('say') else '!'} macOS speech {shutil.which('say') or 'not available'}")
    return 0


def cmd_config(args: argparse.Namespace) -> int:
    config = _load_config()
    if args.print:
        print(json.dumps(config, indent=2, ensure_ascii=False))
        return 0
    print(f"Edit this file with your preferred editor: {CONFIG_FILE}")
    return _open_path(CONFIG_FILE)


def cmd_theme(args: argparse.Namespace) -> int:
    config = _load_config()
    if args.list:
        print("\n".join(PALETTES))
        return 0
    if args.preset:
        config["appearance"]["preset"] = args.preset
    if args.accent:
        _rgb(args.accent)
        config["appearance"]["accent"] = args.accent if args.accent.startswith("#") else "#" + args.accent
    _save_config(config)
    _, theme_path = _apply_fresh(config)
    print(f"◈ Updated theme: {theme_path}")
    return 0


def _dashboard(config: dict[str, Any]) -> None:
    profile = config["profile"]
    print("\n╭──────────────────────────────────────────────────────────────────╮")
    print("│  ◈ MY COUSTUME EDITOR SETUP                      PRIVATE ARCHIVE  │")
    print("│  ║▥║  ║▤║  ║▦║  ║▥║  ║▤║  ║▦║  ║▥║  ║▤║  ║▦║                       │")
    print(f"│  {profile['workspace_name'][:52]:<54} │")
    print(f"│  Assistant: {profile['assistant_name'][:43]:<44} │")
    print("├──────────────────────────────────────────────────────────────────┤")
    print("│  [A] Ask assistant     [C] Coding session    [L] Library          │")
    print("│  [T] Theme             [S] Settings           [D] Doctor           │")
    print("│  [Q] Close archive                                                │")
    print("╰──────────────────────────────────────────────────────────────────╯")


def cmd_menu(_args: argparse.Namespace) -> int:
    config = _load_config()
    while True:
        _dashboard(config)
        choice = input("\narchive> ").strip().lower()
        if choice in ("q", "quit", "exit"):
            print("Archive closed. Have a good session.")
            return 0
        if choice in ("a", "ask"):
            prompt = input(f"{config['profile']['assistant_name']}> ").strip()
            if prompt:
                _run_ai(config, prompt)
        elif choice in ("c", "code"):
            cmd_code(argparse.Namespace())
        elif choice in ("l", "library"):
            cmd_library(argparse.Namespace())
        elif choice in ("t", "theme"):
            print("Palettes: " + ", ".join(PALETTES))
            preset = input("Palette name (Enter to cancel): ").strip()
            if preset in PALETTES:
                args = argparse.Namespace(list=False, preset=preset, accent=None)
                cmd_theme(args)
                config = _load_config()
        elif choice in ("s", "settings"):
            cmd_config(argparse.Namespace(print=False))
            config = _load_config()
        elif choice in ("d", "doctor"):
            cmd_doctor(argparse.Namespace())
        else:
            print("Choose A, C, L, T, S, D or Q.")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="desk", description="A customizable Fresh + zsh coding environment")
    parser.add_argument("--version", action="version", version=VERSION)
    sub = parser.add_subparsers(dest="command")
    sub.add_parser("setup", help="configure the workspace for the first time").set_defaults(func=cmd_setup)
    sub.add_parser("install", help="apply Fresh theme and shell profile").set_defaults(func=cmd_install)
    sub.add_parser("doctor", help="inspect local development tools").set_defaults(func=cmd_doctor)
    sub.add_parser("code", help="launch the configured interactive AI coding CLI").set_defaults(func=cmd_code)
    ask = sub.add_parser("ask", help="ask the configured provider from the current directory")
    ask.add_argument("--speak", action="store_true")
    ask.add_argument("prompt", nargs="*")
    ask.set_defaults(func=cmd_ask)
    config = sub.add_parser("config", help="show or open workspace configuration")
    config.add_argument("--print", action="store_true")
    config.set_defaults(func=cmd_config)
    theme = sub.add_parser("theme", help="change editor palette or accent")
    theme.add_argument("--list", action="store_true")
    theme.add_argument("--preset", choices=sorted(PALETTES))
    theme.add_argument("--accent")
    theme.set_defaults(func=cmd_theme)
    sub.add_parser("library", help="browse the ASCII archive") .set_defaults(func=cmd_library)
    speak = sub.add_parser("speak", help="speak text with macOS text-to-speech")
    speak.add_argument("text", nargs="*")
    speak.set_defaults(func=cmd_speak)
    sub.add_parser("voices", help="list available macOS speech voices").set_defaults(func=cmd_voices)
    voice_set = sub.add_parser("voice-set", help="choose a macOS speech voice")
    voice_set.add_argument("name")
    voice_set.set_defaults(func=cmd_voice_set)
    sub.add_parser("menu", help="open the interactive terminal dashboard").set_defaults(func=cmd_menu)
    return parser


def main(argv: list[str] | None = None) -> int:
    args_list = list(sys.argv[1:] if argv is None else argv)
    if not args_list:
        return cmd_menu(argparse.Namespace())
    parser = build_parser()
    args = parser.parse_args(args_list)
    if not hasattr(args, "func"):
        parser.print_help()
        return 0
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
