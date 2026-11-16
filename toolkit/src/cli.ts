#!/usr/bin/env node
import * as fs from "node:fs";
import * as os from "node:os";
import * as path from "node:path";
import { spawnSync } from "node:child_process";

export type JsonObject = Record<string, unknown>;

export const PALETTES = ["library-dark", "deep-blue", "graphite", "paper-amber"] as const;
export const PROVIDERS = ["opencode", "claude", "codex", "gemini", "aider"] as const;

const ROOT = path.resolve(__dirname, "..", "..");
const CONFIG_HOME = process.env.XDG_CONFIG_HOME || path.join(os.homedir(), ".config");
export const CONFIG_PATH = path.join(CONFIG_HOME, "my-coustume-editor-setup", "config.json");

function isObject(value: unknown): value is JsonObject {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function nested(value: unknown, dottedPath: string): unknown {
  return dottedPath.split(".").reduce<unknown>((current, key) => {
    if (!isObject(current) || !Object.prototype.hasOwnProperty.call(current, key)) return undefined;
    return current[key];
  }, value);
}

export function validateConfig(value: unknown): string[] {
  const errors: string[] = [];
  if (!isObject(value)) return ["Configuration root must be a JSON object."];

  const profile = value.profile;
  const appearance = value.appearance;
  const ai = value.ai;
  const voice = value.voice;

  if (!isObject(profile)) errors.push("profile must be an object.");
  else {
    for (const key of ["workspace_name", "assistant_name", "assistant_personality"]) {
      if (typeof profile[key] !== "string" || !profile[key].trim()) {
        errors.push(`profile.${key} must be a non-empty string.`);
      }
    }
  }

  if (!isObject(appearance)) errors.push("appearance must be an object.");
  else {
    if (typeof appearance.preset !== "string" || !PALETTES.includes(appearance.preset as typeof PALETTES[number])) {
      errors.push(`appearance.preset must be one of: ${PALETTES.join(", ")}.`);
    }
    if (typeof appearance.accent !== "string" || !/^#?[0-9a-fA-F]{6}$/.test(appearance.accent)) {
      errors.push("appearance.accent must be a six-digit hex color.");
    }
    if (typeof appearance.animation !== "boolean") errors.push("appearance.animation must be boolean.");
  }

  if (!isObject(ai)) errors.push("ai must be an object.");
  else {
    if (typeof ai.provider !== "string" || !PROVIDERS.includes(ai.provider as typeof PROVIDERS[number])) {
      errors.push(`ai.provider must be one of: ${PROVIDERS.join(", ")}.`);
    }
    if (!isObject(ai.providers)) errors.push("ai.providers must be an object.");
    else {
      for (const name of PROVIDERS) {
        const provider = ai.providers[name];
        if (!isObject(provider) || typeof provider.command !== "string") {
          errors.push(`ai.providers.${name}.command must be configured.`);
        }
      }
    }
  }

  if (!isObject(voice)) errors.push("voice must be an object.");
  else {
    if (typeof voice.enabled !== "boolean") errors.push("voice.enabled must be boolean.");
    if (typeof voice.rate !== "number" || voice.rate < 80 || voice.rate > 400) {
      errors.push("voice.rate must be between 80 and 400.");
    }
  }
  return errors;
}

export function setNested(value: JsonObject, dottedPath: string, nextValue: unknown): void {
  const parts = dottedPath.split(".");
  if (!parts.length || parts.some((part) => !part || ["__proto__", "prototype", "constructor"].includes(part))) {
    throw new Error("Invalid configuration path.");
  }
  let cursor: JsonObject = value;
  for (const part of parts.slice(0, -1)) {
    const existing = cursor[part];
    if (!isObject(existing)) throw new Error(`Unknown configuration path segment: ${part}`);
    cursor = existing;
  }
  const finalKey = parts[parts.length - 1];
  if (!Object.prototype.hasOwnProperty.call(cursor, finalKey)) throw new Error(`Unknown configuration key: ${finalKey}`);
  cursor[finalKey] = nextValue;
}

function readConfig(): JsonObject {
  if (!fs.existsSync(CONFIG_PATH)) {
    throw new Error(`Configuration not found: ${CONFIG_PATH}\nRun ./install.sh first.`);
  }
  const parsed: unknown = JSON.parse(fs.readFileSync(CONFIG_PATH, "utf8"));
  if (!isObject(parsed)) throw new Error("Configuration root must be an object.");
  return parsed;
}

function backupAndWrite(config: JsonObject): void {
  const errors = validateConfig(config);
  if (errors.length) throw new Error(`Refusing to save invalid configuration:\n- ${errors.join("\n- ")}`);

  const dir = path.dirname(CONFIG_PATH);
  fs.mkdirSync(dir, { recursive: true });
  const stamp = new Date().toISOString().replace(/[:.]/g, "-");
  fs.copyFileSync(CONFIG_PATH, `${CONFIG_PATH}.backup-${stamp}`);
  const temp = path.join(dir, `.config-${process.pid}-${Date.now()}.tmp`);
  try {
    fs.writeFileSync(temp, `${JSON.stringify(config, null, 2)}\n`, { encoding: "utf8", mode: 0o600 });
    fs.renameSync(temp, CONFIG_PATH);
  } catch (error) {
    try { fs.unlinkSync(temp); } catch { /* no temp file remains */ }
    throw error;
  }
}

function executableExists(command: string): boolean {
  const paths = (process.env.PATH || "").split(path.delimiter);
  return paths.some((dir) => {
    const candidate = path.join(dir, command);
    try {
      fs.accessSync(candidate, fs.constants.X_OK);
      return true;
    } catch {
      return false;
    }
  });
}

function runDoctor(): number {
  const binaryNames = process.platform === "win32" ? ["editor-doctor.exe"] : ["editor-doctor"];
  const candidates = binaryNames.flatMap((name) => [
    path.join(path.dirname(CONFIG_PATH), "..", "..", "bin", name),
    path.join(os.homedir(), ".local", "bin", name),
  ]);
  const binary = candidates.find((candidate) => fs.existsSync(candidate)) ||
    (executableExists("editor-doctor") ? "editor-doctor" : undefined);

  let result;
  if (binary) {
    result = spawnSync(binary, ["--json"], { encoding: "utf8" });
  } else if (executableExists("go")) {
    result = spawnSync("go", ["run", "./cmd/editor-doctor", "--json"], { cwd: ROOT, encoding: "utf8" });
  } else {
    console.error("Go diagnostic helper is not installed. Install Go and run: go build -o ~/.local/bin/editor-doctor ./cmd/editor-doctor");
    return 127;
  }

  if (result.error) {
    console.error(result.error.message);
    return 1;
  }
  if (result.stdout) {
    try {
      const report = JSON.parse(result.stdout) as { checks?: Array<{ name: string; status: string; detail: string }> };
      console.log("MY COUSTUME EDITOR SETUP · SYSTEM REPORT");
      for (const check of report.checks || []) {
        const marker = check.status === "ok" ? "✓" : check.status === "warning" ? "!" : "×";
        console.log(`${marker} ${check.name.padEnd(18)} ${check.detail}`);
      }
    } catch {
      process.stdout.write(result.stdout);
    }
  }
  if (result.stderr) process.stderr.write(result.stderr);
  return result.status ?? 1;
}

function printHelp(): void {
  console.log(`My coustume editor setup · advanced toolkit

Usage:
  editor-tools doctor
  editor-tools config validate [path]
  editor-tools config get <dotted.path>
  editor-tools config set <dotted.path> <JSON-value>
  editor-tools providers
  editor-tools themes
  editor-tools themes preview <palette>
  editor-tools --version

Commands:
  doctor                 Run the Go native system diagnostic
  config validate        Validate the workspace config
  config get             Read one config value
  config set             Safely update one existing config value
  providers              List AI provider presets and availability
  themes                 List built-in Fresh palettes`);
}

function main(args: string[]): number {
  try {
    const [command, subcommand, ...rest] = args;
    if (!command || command === "--help" || command === "-h") {
      printHelp();
      return 0;
    }
    if (command === "--version" || command === "-v") {
      console.log("0.3.1");
      return 0;
    }
    if (command === "doctor") return runDoctor();

    if (command === "themes") {
      if (subcommand === "preview") {
        const palette = rest[0];
        if (!palette || !PALETTES.includes(palette as typeof PALETTES[number])) {
          throw new Error(`Choose a palette: ${PALETTES.join(", ")}`);
        }
        console.log(`\n╭─ ${palette.toUpperCase()} ─────────────────────────────╮`);
        console.log("│  ║▥║  ║▤║  ║▦║     const idea = \"make something\"  │");
        console.log("│  └── subdued surfaces · readable contrast ────────┘");
        console.log("╰───────────────────────────────────────────────────╯");
        return 0;
      }
      console.log(PALETTES.join("\n"));
      return 0;
    }

    if (command === "config") {
      const config = readConfig();
      if (subcommand === "validate") {
        const errors = validateConfig(config);
        if (errors.length) {
          console.error(errors.map((error) => `- ${error}`).join("\n"));
          return 1;
        }
        console.log(`Configuration is valid: ${CONFIG_PATH}`);
        return 0;
      }
      if (subcommand === "get") {
        const key = rest[0];
        if (!key) throw new Error("Usage: editor-tools config get <dotted.path>");
        const value = nested(config, key);
        if (value === undefined) throw new Error(`Unknown configuration path: ${key}`);
        console.log(typeof value === "string" ? value : JSON.stringify(value, null, 2));
        return 0;
      }
      if (subcommand === "set") {
        const [key, ...rawParts] = rest;
        const raw = rawParts.join(" ");
        if (!key || !raw) throw new Error("Usage: editor-tools config set <dotted.path> <JSON-value>");
        let value: unknown;
        try { value = JSON.parse(raw); } catch { value = raw; }
        setNested(config, key, value);
        backupAndWrite(config);
        console.log(`Updated ${key}. A timestamped backup was retained.`);
        return 0;
      }
      throw new Error("Use config validate, config get, or config set.");
    }

    if (command === "providers") {
      const config = readConfig();
      const selected = nested(config, "ai.provider");
      console.log("AI PROVIDERS");
      for (const name of PROVIDERS) {
        const provider = nested(config, `ai.providers.${name}`);
        const executable = isObject(provider) && typeof provider.command === "string" ? provider.command : name;
        const found = executableExists(executable);
        console.log(`${selected === name ? "●" : "○"} ${name.padEnd(10)} ${found ? "available" : "not installed"} (${executable})`);
      }
      return 0;
    }
    throw new Error(`Unknown command: ${command}`);
  } catch (error) {
    console.error(error instanceof Error ? error.message : String(error));
    return 1;
  }
}

if (require.main === module) process.exitCode = main(process.argv.slice(2));
