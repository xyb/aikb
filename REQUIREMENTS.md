<sub><b>🌐 English</b> · <a href="REQUIREMENTS.zh.md">中文（详细历史规格）</a></sub>

# Requirements

Hardware and toolchain matrix for `aikb`.

> The Chinese version is the original detailed spec for the M5StickC / Plus variants (button feedback, LED breathing, AXP192 quirks, etc.) kept for historical reference. The English version below is the lean cross-device matrix.

## Supported devices

| Device | SoC | Display | Flash | PSRAM | BLE name | FQBN |
|---|---|---|---|---|---|---|
| M5StickC | ESP32-PICO-D4 | 80×160 ST7735S | 4 MB | — | `M5StickC-KB` | `m5stack:esp32:m5stack_stickc` |
| M5StickC Plus | ESP32-PICO-D4 | 135×240 ST7789v2 | 4 MB | — | `M5StickCP-KB` | `m5stack:esp32:m5stack_stickc_plus` |
| M5Cardputer | ESP32-S3 | 240×135 GC9107 | 8 MB | 8 MB OPI | `Cardputer-KB-XXXX` | `m5stack:esp32:m5stack_cardputer:PartitionScheme=huge_app,PSRAM=opi` |

The `XXXX` in the Cardputer's BLE name is the last 4 hex characters of the BLE MAC. Same suffix is used for the AP SSID and the mDNS hostname (`cardputer-kb-XXXX.local`).

## Toolchain

| Item | Version | Notes |
|---|---|---|
| Arduino CLI | any recent (verified 0.35+) | the `Makefile` shells out to it |
| `m5stack:esp32` core | 3.2.5 | board package; install via Boards Manager |
| ESP32-Arduino IDF | 5.4 | comes with the M5Stack core |
| ESP32-BLE-Keyboard | 0.3.2 | `T-vK/ESP32-BLE-Keyboard`, install from GitHub manually |
| NimBLE-Arduino | **1.4.3** (pinned) | 2.x changed the API and breaks ESP32-BLE-Keyboard |
| M5Cardputer / M5GFX / M5Unified | latest | from M5Stack |

## Installing libraries

```sh
arduino-cli core install m5stack:esp32@3.2.5
arduino-cli lib install "NimBLE-Arduino@1.4.3"
arduino-cli lib install "M5Cardputer"
# ESP32-BLE-Keyboard isn't on the registry — install from GitHub:
arduino-cli lib install --git-url https://github.com/T-vK/ESP32-BLE-Keyboard.git
```

After installing, edit `~/Arduino/libraries/ESP32_BLE_Keyboard/BleKeyboard.h` and uncomment `#define USE_NIMBLE` near the top (defining it from the sketch is too late).

## Hard constraints

(See `CLAUDE.md` for the full list and the reasons.)

- `USE_NIMBLE` must be defined inside `BleKeyboard.h` itself, not the sketch.
- M5Cardputer's `Keyboard_def.h` macro names collide with `BleKeyboard.h`; the sketch `#undef`s the conflicts.
- CardPuter FQBN must include both `PartitionScheme=huge_app` and `PSRAM=opi`.

## Build artifacts

| Path | Notes |
|---|---|
| `build/cardputer/aikb.ino.bin` | flash @ 0x10000 |
| `build/cardputer/aikb.ino.bootloader.bin` | flash @ 0x1000 |
| `build/cardputer/aikb.ino.partitions.bin` | flash @ 0x8000 |

The Makefile handles all three offsets via the `m5stack:esp32` upload command. There is a fallback path that wraps `esptool` with a small Python shim to handle USB devices whose IOKit names contain non-UTF-8 bytes (a known macOS quirk that crashes esptool's bundled pyserial).

## Configuration storage

NVS namespace `kb`:

| Key | Type | Notes |
|---|---|---|
| `binds` | bytes | versioned blob, header `0xFE [version] [count]`, then 74 bytes per binding |
| `ssid` | String | up to 32 chars |
| `pass` | String | up to 63 chars |
| `preset` | String | last preset name picked in the dropdown |
| `cfg_boot` | bool | one-shot, set by request, cleared on next boot |
| `force_ap` | bool | one-shot, set when user picks "switch to AP" |

## Network surface

The HTTP server only runs while in **config mode** (BLE is off then). See `ARCHITECTURE.md` for the endpoint table.

The AP is open (no password); SSID is shown on the LCD. Config mode auto-exits to BLE after 10 minutes of HTTP idleness so the AP doesn't stay up indefinitely.
