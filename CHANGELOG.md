# Changelog

All notable changes to **aikb** are listed here.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

(Nothing yet.)

## [0.1.0] — 2026-05-05

First public release. Single-file Arduino sketch covering three M5Stack devices.

### Added

- **BLE HID keyboard** for M5Cardputer (ESP32-S3), M5StickC and M5StickC Plus (ESP32-PICO-D4) via one codebase + per-device conditional compilation.
- **Mod-tap state machine**: every modifier (Ctrl / Opt / Fn / Shift / Alt) supports single / double / triple-click and long-press with a per-binding millisecond threshold.
- **`Binding` data model**: trigger key (modifier or literal char) + event + 4 modifier checkboxes + target action key + free-text comment. 16 bindings max, persisted to NVS with a 3-byte schema header (`0xFE` magic + version + count).
- **Default presets**: `LazyTyper + iTerm2` (12 bindings: Ctrl→Opt+Tab, Fn→Enter, ` `` `→Esc, 1-8→Cmd+1-8) and `Passthrough`.
- **CardPuter WiFi config mode**:
  - Trigger via Fn long-press 5s, USB serial `config\n`, or BLE Caps Lock LED toggling 6 times in 2s.
  - STA mode (WiFi creds in NVS) → web UI at `http://<ip>/` and `http://cardputer-kb-XXXX.local/` (XXXX = MAC last 4 hex, lets multiple devices coexist).
  - AP fallback (open network), SSID shown on the LCD; auto-exits to BLE after 10 minutes of HTTP idleness.
  - Web UI: preset dropdown, per-binding row editor, JSON export/import, conflict detection, EN / 中文 i18n toggle, force-AP-on-next-boot button.
  - LCD live status with physical `[A]` swap mode / `[Q]` exit-to-BLE keys.
- **Hardened HTTP layer**:
  - Escape-aware JSON parser (`\"`, `\\`, `\n`, `\t`, `\r`).
  - String-aware object boundary detection (`{` `}` inside string fields no longer truncate parsing).
  - Range-checked enums for trigger / event / action; SSID ≤ 32 chars; password ≤ 63 chars.
  - NVS schema versioning so older blobs fall back to default cleanly.
- **LovyanGFX double-buffered LCD** (CardPuter, PSRAM=opi):
  - Full-screen `g_canvas` (240×135) framebuffer.
  - 200×60 `g_banner` overlay sprite + `g_restore` save/restore region for the per-keystroke flash.
  - Eliminates the visible top-to-bottom SPI scan that single-buffered drawing produced.
- **Boot splash** — yellow "Booting..." big text rendered immediately after `M5Cardputer.begin()` to fill the dead window before WiFi negotiation.
- **`/api/status`** JSON includes the firmware version (`v<VERSION>+<git-sha>[-dirty]` + ISO 8601 last-commit date for reproducible builds), mode, SSID, IP, RSSI, mDNS, uptime, battery, binding count, free heap.
- **`/api/screenshot`** returns the LCD as a 24-bit BMP for remote diagnostics.
- **Dev USB serial commands**: `config`, `wifi <ssid> <pass>`, `wifi-clear`.
- **Bilingual documentation**: `README.md` / `README.zh.md` / `REQUIREMENTS.md` / `REQUIREMENTS.zh.md`, plus `ARCHITECTURE.md` and `CLAUDE.md` (AI-collaborator context).
- **MIT license** (`LICENSE`).

[Unreleased]: https://github.com/xyb/aikb/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/xyb/aikb/releases/tag/v0.1.0
