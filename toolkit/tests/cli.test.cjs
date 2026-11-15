const test = require("node:test");
const assert = require("node:assert/strict");
const { validateConfig, setNested, PALETTES, PROVIDERS } = require("../dist/cli.js");

function validConfig() {
  return {
    profile: {
      workspace_name: "Archive",
      assistant_name: "Mori",
      assistant_personality: "Calm and precise"
    },
    appearance: {
      preset: "library-dark",
      accent: "#83B7E8",
      animation: true
    },
    ai: {
      provider: "opencode",
      providers: Object.fromEntries(PROVIDERS.map((name) => [name, { command: name }]))
    },
    voice: { enabled: true, rate: 178 }
  };
}

test("accepts a valid complete workspace config", () => {
  assert.deepEqual(validateConfig(validConfig()), []);
});

test("rejects a non-object root", () => {
  assert.match(validateConfig([])[0], /root must be a JSON object/);
});

test("rejects unsupported palette, bad accent and invalid provider", () => {
  const config = validConfig();
  config.appearance.preset = "neon";
  config.appearance.accent = "blue";
  config.ai.provider = "unknown";
  const errors = validateConfig(config).join(" ");
  assert.match(errors, /appearance.preset/);
  assert.match(errors, /appearance.accent/);
  assert.match(errors, /ai.provider/);
});

test("requires all configured provider commands", () => {
  const config = validConfig();
  delete config.ai.providers.aider;
  assert.match(validateConfig(config).join(" "), /aider.command/);
});

test("updates a known nested setting", () => {
  const config = validConfig();
  setNested(config, "appearance.preset", "graphite");
  assert.equal(config.appearance.preset, "graphite");
});

test("rejects unknown paths and prototype-pollution segments", () => {
  const config = validConfig();
  assert.throws(() => setNested(config, "appearance.unknown", true), /Unknown configuration key/);
  assert.throws(() => setNested(config, "__proto__.polluted", true), /Invalid configuration path/);
  assert.throws(() => setNested(config, "appearance.toString", "polluted"), /Unknown configuration key/);
});

test("does not resolve inherited properties as configuration values", () => {
  const config = validConfig();
  assert.throws(() => setNested(config, "appearance.constructor", "unsafe"), /Invalid configuration path/);
});

test("palette and provider catalogues are populated", () => {
  assert.ok(PALETTES.includes("deep-blue"));
  assert.ok(PROVIDERS.includes("opencode"));
});
