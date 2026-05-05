<sub><a href="README.md">🌐 English</a> · <b>中文</b></sub>

# aikb

把 **M5Cardputer / M5StickC / M5StickC Plus** 变成一个所有按键都能自定义的小蓝牙键盘。

### 我为什么做这个

现在跟 AI 的对话越来越多 —— 问一句、等回答、再问下一句。瓶颈不是打字速度，是打字姿势。我想坐在沙发上、躺着、戴个无线麦克风，靠一根拇指就跟 AI 说话，而不是被键盘拴在桌前。

所以：一个小设备拿在手里，拇指按到的位置一个键。按一下开始讲话，再按一下结束。另一个键发回车提交。Cardputer 上还有数字行 + Esc + 删除，足够在几个 AI 对话或终端 tab 之间切换，整个过程不用碰电脑。设备小、USB-C 充电，配对就是个普通蓝牙键盘。

### 你可能想要它的几个理由

- **给语音输入 app 一个物理按键**。按一下开始说话，再按一下结束。默认预设是给 [LazyTyper](https://lazytyper.com/) 配的；改成你自己用的那个语音 app 的快捷键就行。
- **不用走到电脑前就能切终端 tab**。`1`–`8` 直接发 `Cmd+1`–`Cmd+8`，iTerm2 / Ghostty / Terminal 各开 8 个 tab 一键切。
- **每个修饰键能干 4 件事**：单击 / 双击 / 三击 / 长按各对应不同动作。一个小键盘榨出最多功能。
- **改键不用重写代码**。CardPuter 连家庭 WiFi 起一个网页，浏览器里改完保存就行。
- **多台设备能共存**。每台自动有不同名字（`cardputer-kb-XXXX.local`）和不同 AP 密码，不冲突。
- **一根 USB-C 搞定**：烧录、调试、充电都用它。

> 个人项目，MIT 协议。我只在自己的设备和 macOS 上测过，不过 BLE HID 这层是标准协议，跟什么 host 都能配对。

## 快速上手

```sh
# CardPuter（侧边开关拨到 OFF 烧录最稳）
make flash-card

# StickC Plus / StickC
make flash-cp
make flash-c

# 串口监视（115200）
make monitor-card
```

烧好后 host 端配对 BLE 设备（`Cardputer-KB-XXXX` / `M5StickC-KB` / `M5StickCP-KB`），默认按键映射见下方[默认键位](#默认键位)。

### Cardputer 配置模式

按住 **Fn 键 5 秒**。屏幕黄屏闪一下 "Config Mode"，设备重启进 WiFi 配置模式。

- NVS 已存 WiFi 凭据 → STA 模式 → web UI: `http://<ip>/` 和 `http://cardputer-kb-XXXX.local/`
  （XXXX 是 BLE MAC 后 4 位 hex，多设备不冲突）。
- NVS 空 / STA 失败 → AP fallback。SSID `CardPuter-KB-XXXX`（屏幕上显示）；web UI 在 `http://192.168.4.1/`。

Web UI 能做：

- 选预设方案（`LazyTyper + iTerm2`，`Passthrough`）。
- 编辑任意 binding：触发键、修饰键 checkbox（Cmd/Opt/Ctrl/Shift）、事件（单/双/三击/长按 + 自定义毫秒）、目标动作键。任意增删行。
- 每条 binding 加文字说明。
- 右上角切 EN / 中文（localStorage 持久化）。
- 整套配置 JSON 导出 / 导入。
- 一键 STA ↔ AP 模式切换（自动重启）。

LCD 同时显示实时状态，并响应物理按键：`[A]` 切模式，`[Q]` 退回 BLE。

### 开发期 USB 串口命令

```
config             # 直接进配置模式（不用按 Fn 5 秒）
wifi <ssid> <pass> # 写 WiFi 凭据到 NVS（不重启）
wifi-clear         # 清掉 NVS 里的 WiFi 凭据
```

## 默认键位

### M5StickC / M5StickC Plus

竖握，USB 朝上。

| 按键 | 发送 | 用途 |
|---|---|---|
| Button A（正面大按键） | `Opt+Tab` | 语音输入快捷键 |
| Power 键（侧面） | `Enter` | 回车（响应延迟 100-200 ms，AXP192 硬件限制） |
| Button B（侧面） | — | 仅唤醒屏幕 |

### M5Cardputer

横握，让 `` ` → Ctrl → Fn → Tab `` 这一列正好在拇指下方。

| 按键 | 发送 | 用途 |
|---|---|---|
| `1`-`8` | `Cmd+1` … `Cmd+8` | iTerm2 切 tab |
| `` ` `` | `Esc` | 退出 |
| `Ctrl` | `Opt+Tab` | 语音输入快捷键 |
| `Fn` | `Enter` | 回车（按住 5 秒进配置模式） |

## 编译依赖

- Arduino CLI
- `m5stack:esp32` core（实测 3.2.5）
- [T-vK/ESP32-BLE-Keyboard](https://github.com/T-vK/ESP32-BLE-Keyboard) — 从 GitHub 手动装
- **NimBLE-Arduino 1.4.3** — 2.x API 不兼容
- `USE_NIMBLE` **必须在 `BleKeyboard.h` 库源文件里定义**（在 sketch 里定义太晚不生效）

CardPuter FQBN 带 `PartitionScheme=huge_app,PSRAM=opi`（`Makefile` 已配好）。PSRAM 是 LCD 双缓冲 sprite 的硬性依赖。

## 更多

- **烧录或配对遇到问题** → [`TROUBLESHOOTING.md`](TROUBLESHOOTING.md)（英文）

## 文件

| 路径 | 说明 |
|---|---|
| `aikb.ino` | 整个固件（单文件，按设备条件编译） |
| `Makefile` | `make flash-{c,cp,card}` 和 `make monitor-{c,cp,card}` |
| `scripts/trigger-config.sh` | macOS AppleScript，连按 Caps Lock 远程触发 CardPuter 进配置模式（host 上 Caps Lock 必须可发） |
| `ARCHITECTURE.md` | 模块布局、数据结构、dispatch 流程 |
| `REQUIREMENTS.md` | 硬件 / 库版本矩阵 |
| `CLAUDE.md` | AI 辅助贡献者用的约定 |

## 开源协议

[MIT](LICENSE) © 解彦博 (Xie Yanbo)，2026.
