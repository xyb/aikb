# Architecture

A high-level walkthrough of `aikb.ino` (~2700 lines, single-file Arduino sketch).

## Why one big file

The Arduino preprocessor concatenates `.ino` files in alphabetical order and auto-generates function prototypes from the result. Splitting into multiple `.ino` files works but the auto-prototype step is finicky (forward declarations of struct types fail). For a sketch this size, one file + clear section markers is the lower-friction option.

## Per-device conditional compilation

Three M5Stack boards share the same sketch, gated by Arduino-defined macros:

```c
#define IS_CARDPUTER (defined(ARDUINO_M5STACK_CARDPUTER))

#if IS_CARDPUTER
  ...                                      // M5GFX, Cardputer keyboard scan, WiFi/HTTP, sprites
#elif defined(ARDUINO_M5STACK_STICKC_PLUS)
  ...                                      // M5StickC Plus (135x240 ST7789v2)
#else
  ...                                      // M5StickC (80x160 ST7735S)
#endif
```

Things that vary per device:

- LCD driver, screen dimensions, font sizes
- Power management (AXP192 vs Cardputer's IP5306)
- Button layout (which physical button → which BLE keystroke)
- The whole WiFi/HTTP config-mode subsystem (CardPuter only — the StickC variants don't have RAM headroom)

Things that are shared:

- BLE setup (`bleKeyboard`, custom `MyKeyboardCallbacks` for Caps Lock LED capture)
- The `MAX_BINDINGS`-sized `g_config` array and its NVS pack/unpack
- The `executeBinding()` dispatcher

## Data model

```
struct Binding {           // 74 bytes packed
  uint8_t  trigger;        // TK_NONE | TK_CTRL | TK_OPT | TK_FN | TK_KEY | TK_SHIFT | TK_ALT
  uint8_t  trigger_key;    // ASCII char when trigger == TK_KEY
  uint8_t  event;          // TEV_SINGLE | TEV_DOUBLE | TEV_TRIPLE | TEV_LONG
  uint16_t long_ms;        // long-press threshold (TEV_LONG only)
  uint8_t  cmd, opt, ctrl, shift;   // modifiers OR'd into the BLE report
  uint8_t  action;         // AK_* enum: target action key
  char     comment[64];    // user-visible note
};

struct KbConfig { Binding bindings[16]; uint8_t count; };
```

The `AK` (ActionKey) enum covers special keys (Enter, Tab, Esc…), F1–F12, a–z, 0–9, and the standard punctuation. Mapping `AK_x → BLE keycode` is `akToKey()`; mapping `AK_x → display label` is `akName()`.

## NVS layout

```
key "binds" : [0xFE magic][version][count][count × 74 bytes Binding]
key "ssid"  : String
key "pass"  : String
key "preset": String (last_preset name, for the dropdown to remember)
key "force_ap" : bool (one-shot, cleared on read)
key "cfg_boot" : bool (one-shot)
```

The magic byte (`0xFE` > `MAX_BINDINGS=16`) lets us distinguish a versioned blob from older formats; `loadConfig()` falls back to `PRESET_LAZYTYPER` on any mismatch.

## Dispatch loop (BLE mode)

```
loop()
 ├── pollMod(&ctrl/&opt/&fn/&shift/&alt)        — every frame, regardless of isChange
 │   └── on tap window expiry → executeBinding via findBinding(TK_x, TEV_SINGLE/DOUBLE/TRIPLE)
 ├── if (Keyboard.isChange())
 │   ├── on press edge: reset usedAsModifier, set pressStart, onModPress
 │   ├── on release edge: onModRelease (which fires single/double/triple via tap-window state machine)
 │   ├── for each character key c:
 │   │   ├── ctrl+opt layer (mouse scroll), fn layer (arrow keys), modifier-held send_with_mods,
 │   │   └── otherwise: dispatchKeyTap(c)
 │   │       └── findBinding(TK_KEY, TEV_SINGLE, c)
 │   └── special keys (Enter/Backspace/Space/Tab) go through dispatchKeyTap too in normal mode
 └── Fn long-press 5s → reboot into config mode
```

`ModTapState` (one per modifier) holds `press_start`, `last_release`, `tap_count`, `long_fired`. The `pollMod()` in the outer block runs every frame so a quiet hold-without-release still fires the long-press timer.

`fnPressStart` gets explicitly cleared on Fn release — without that, a stale start time from a previous press makes the next short Fn press look like a 5-second hold and bounces straight into config mode.

## Config mode (CardPuter only)

Triggered by:

1. Fn long-press 5 s
2. USB serial `config\n`
3. BLE Caps Lock LED toggling 6+ times in 2 s (AppleScript drives this)

Flow:

1. `setupConfigMode()` reads `force_ap` flag. If true → `startApMode()`. Otherwise `tryStaConnect()`; if STA fails → `startApMode()`.
2. `startApMode()` calls `WiFi.softAP(...)` (open network), registers HTTP routes, draws AP screen.
3. `tryStaConnect()` connects with stored creds, registers mDNS as `cardputer-kb-XXXX.local` (also derived from MAC), draws STA screen.
4. `configModeLoop()` services HTTP and watches for the keys `[A]` (swap mode → set/clear `force_ap` + `cfg_boot` + reboot) and `[Q]` (clear `cfg_boot` + reboot).

### HTTP API

| Endpoint | Method | Returns |
|---|---|---|
| `/` | GET | the index HTML (single-page form) |
| `/api/config` | GET | `{firmware, last_preset, bindings:[…]}` |
| `/api/presets` | GET | array of `{name, bindings}` |
| `/api/status` | GET | `{firmware, mode, wifi_ssid, ip, rssi, mdns, uptime_s, battery, binding_count, …}` |
| `/api/screenshot` | GET | live BMP of the LCD (240×135 24-bit) |
| `/api/wifi/scan` | GET | `[{ssid, rssi, enc}]` |
| `/save` | POST | accepts `{ssid, pass, last_preset, bindings:[…]}` then reboots |
| `/cancel` | POST | clear cfg_boot and reboot |
| `/api/switch-to-ap` | POST | set force_ap + cfg_boot, reboot |
| `/api/reboot` | POST | reboot (no flag changes) |

### Hardened JSON parser

The HTTP body is parsed without ArduinoJson to keep flash use down. Two key helpers:

- `findJsonObjectEnd(body, start)` walks `{ }` with proper string-quote tracking, so a `}` inside a comment field does not truncate the object.
- `jsonFindStr(body, key)` is escape-aware: `\"`, `\\`, `\n`, `\t`, `\r` are unescaped properly.

`handleSave()` range-checks every enum (trigger, event, action) and string length (SSID ≤ 32, password ≤ 63) before accepting.

## LCD double-buffering

CardPuter only. PSRAM (`PSRAM=opi`) backs three LovyanGFX sprites:

- `g_canvas` (240 × 135 × 16bpp, 64 KB) — the BLE main screen framebuffer. `drawStatus()` paints to this then `pushSprite(0,0)` once.
- `g_banner` (200 × 60, 24 KB) — the per-keystroke flash overlay.
- `g_restore` (200 × 60, 24 KB) — saved copy of the canvas region beneath the banner; pushed back on flash dismiss.

Without this, every key press caused a visible top-to-bottom SPI scan when the screen redrew. With partial-region push on both show and hide, only ~36% of the screen ever changes per keystroke and the flicker disappears.

## i18n

Web UI text is annotated with `data-i18n="key"` (or `data-i18n-ph="key"` for placeholders). A JS dictionary `I18N = { en: {...}, zh: {...} }` is emitted server-side. `applyLang(l)` walks the DOM and replaces `textContent` / `placeholder`. JS-side strings call `t(key)`. Persisted in `localStorage`. Initial language follows `navigator.language` (zh-* → 中文, otherwise English).

## Versioning

Single source of truth is the top-level `VERSION` file (SemVer 2.0.0, e.g. `0.1.0` or `0.2.0-dev` between releases). `Makefile` reads it, appends `+<git-short-sha>` and `-dirty` if the working tree differs from `HEAD`, and feeds the result through `-DFW_VERSION="…"`. `BUILD_DATE` is the last commit's ISO 8601 committer date (`git log -1 --format=%cI`), so a clean rebuild from the same commit produces a byte-identical binary. The strings surface in:

- `Serial.printf("[boot] firmware: …")`
- `/api/status` `firmware` field

Release flow: edit `VERSION` to the intended SemVer (drop `-dev`), update `CHANGELOG.md`, commit, then `git tag v$(cat VERSION)` and bump `VERSION` to the next `X.Y.Z-dev`. The git tag is expected to match `v` + `VERSION`.

NVS schema versioning (one byte) and firmware versioning are independent on purpose: a NVS migration does not always need a new release, and a release rarely needs a NVS migration.

## Things deliberately not done

- **Not** OTA updates (USB-only flashing keeps the boot path simple).
- **Not** per-request auth on the web UI — config mode auto-exits to BLE after a few minutes of HTTP idleness.
- **Not** MQTT / Home Assistant / cloud bridge — this is a HID device, not an IoT one.
