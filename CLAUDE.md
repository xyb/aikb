# CLAUDE.md — context for AI-assisted contributions

This file is read automatically by Claude Code (and similar tools) when working in this repo. Read it before making changes.

## What this is

Single-file Arduino sketch (`aikb.ino`, ~2700 lines) for a BLE HID keyboard that runs on three M5Stack devices. See `ARCHITECTURE.md` for the module map.

## Hard constraints

These have bitten us before. Don't undo them:

- **NimBLE-Arduino must be 1.4.3.** 2.x changed the API and the `ESP32-BLE-Keyboard` library does not compile against it.
- **`USE_NIMBLE` must be defined inside `BleKeyboard.h` itself**, not in the sketch. Defining in the sketch is too late — the library headers have already pulled in classic BluedroidBLE by then.
- **CardPuter `Keyboard_def.h` collides with `BleKeyboard.h`.** The sketch `#undef`s the offending macros (`KEY_RETURN`, `KEY_TAB`, `KEY_BACKSPACE`, …). If you add new BleKeyboard keycodes, check the M5Cardputer Keyboard_def for collisions.
- **CardPuter FQBN must include `PSRAM=opi`**, not `enabled` or `disabled`. The Cardputer ships OPI PSRAM; without `opi` set, the LovyanGFX sprites silently fail to allocate and the LCD double-buffer code path crashes.
- **CardPuter partition scheme must be `huge_app`** (4 MB flash, BLE+WiFi+WebServer combined exceeds the default 1.3 MB app partition).

## Conventions

- **Comments are scarce by design.** Don't add `// 这段做什么` style narration; the code names already say what. Add a comment only for *why* — a hidden constraint, a past bug, a workaround. See the existing `// fnPressStart cleared on release to avoid stale-trigger bug …` style.
- **Strings the user sees go through i18n.** Put English in the `I18N.en` dictionary, Chinese in `I18N.zh`, and tag the HTML element with `data-i18n="key"` (or `data-i18n-ph` for placeholders). JS code calls `t('key')`.
- **Don't introduce a separate `.ino` file.** Arduino's auto-prototype generator gets confused with multi-file sketches once forward-declared structs enter the picture. We have one file by design; section markers + `#if IS_CARDPUTER / #elif / #else` are the way.
- **NVS schema changes need a version bump.** The 3-byte header is `[0xFE magic][version][count]`. Bump `NVS_SCHEMA_VERSION` and decide migration vs. fall-back-to-default; right now we fall back.
- **HTTP handlers must range-check.** `findJsonObjectEnd()` and the escape-aware `jsonFindStr()` are there for a reason — don't go back to plain `indexOf('}')`. Range-check enum fields before `(uint8_t)`-casting them into the `Binding`.

## Build & flash

```sh
make flash-card     # CardPuter (uses arduino-cli, with patched esptool fallback for noisy USB names)
make flash-cp       # StickC Plus
make flash-c        # StickC
make monitor-card   # 115200, just `arduino-cli monitor`
```

The Makefile injects `FW_VERSION` (from `git describe`) and `BUILD_DATE` (UTC ISO 8601) at build time. Available in the binary as `FIRMWARE_VERSION`.

## Dev iteration loop (CardPuter)

After flashing, fastest dev cycle is:

```sh
echo "config" > /dev/cu.usbmodem1101                # reboot into config mode
sleep 12                                            # STA connect
curl -s http://192.168.50.109/                      # or your STA IP
```

If you change WiFi-related code and need to test the AP fallback path, `echo "wifi-clear" > /dev/cu.usbmodem1101` first.

## Privacy

- **No personal info in committed code.** No real WiFi SSIDs/passwords, no MAC addresses other than the `XXXX` placeholder, no internal hostnames. The pre-public commit history was rewritten as a single `initial public release`; don't reintroduce.

## Things to avoid

- Adding rate limiting / per-request auth to the HTTP API. Config mode auto-exits to BLE after 10 minutes of HTTP idleness, which is the only timeout we want to maintain.
- Adding OTA updates (USB-only flashing keeps the bootloader simple).
- Adding cloud bridges / MQTT / Home Assistant integration. This is a HID device.
- Touching the early-boot Display init order. The sequence is `M5Cardputer.begin()` → fillScreen(BLACK) → "Booting..." splash → loadConfig → setupConfigMode → drawConfigScreen. Anything before the splash is unreachable for the user.

## Multi-model review

For non-trivial design changes, run a cross-model review (GPT/Kimi/Gemini) before merging — the firmware is exposed on the network in config mode, so security regressions matter.
