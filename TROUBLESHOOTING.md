# Troubleshooting

## Build / upload

- **macOS upload fails with `UnicodeDecodeError`** — esptool's bundled pyserial chokes on USB devices whose IOKit name contains non-UTF8 bytes. The `Makefile` falls back to a monkey-patched esptool automatically; if that also fails, try a different USB port or set `PORT_CARD=/dev/cu.usbmodemXXXX` explicitly.
- **`USE_NIMBLE` not defined** — the macro must be set *inside* `BleKeyboard.h` (the library header), not in the sketch. The sketch is compiled after the BLE library, so a sketch-level `#define` is too late. Edit `~/Arduino/libraries/ESP32_BLE_Keyboard/BleKeyboard.h` and uncomment `#define USE_NIMBLE`.
- **NimBLE 2.x build errors** — pin to NimBLE-Arduino 1.4.3; the 2.x API is incompatible.
- **Cardputer LCD black / `sprite alloc FAILED` on boot** — PSRAM isn't enabled. The Makefile FQBN already sets `PSRAM=opi`, so this usually means a stale build cache: `make clean && make build-card`.

## Runtime

- **BLE pairing won't take** — reset Bluetooth on the host (macOS: hold ⌥ while clicking the Bluetooth menu → Reset). On the device, only erase NVS as a last resort (`esptool.py erase_flash`); doing so also wipes saved bindings.
- **Forgot the WiFi password / can't reach the device on STA** — hold Fn for 5 s to drop into config mode; the AP fallback comes up automatically when STA fails. SSID and per-device password are shown on the LCD.
- **Web UI loads blank or 404** — make sure you reach the device on its mDNS name (`cardputer-kb-XXXX.local`), not the generic `cardputer-kb.local`. The XXXX suffix is the last 4 hex of the BLE MAC, also printed on the LCD in config mode.
