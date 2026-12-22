# Wanda — ESP32-S3 DeskPet

An AI-powered desktop companion robot built on the **ESP32-S3 N16R8** (`16 MB Flash`, `8 MB OPI PSRAM`) running custom **`xiaozhi-esp32` v2.6.0** firmware. Features the offline **"Hey Wanda"** WakeNet9 wake word, multi-AI voice chat (**XiaoZhi**, **Gemini**, and **Groq**), a dark-mode 4-tab Touch UI, Pomodoro Focus Timer with a break-only Dino mini-game, live weather, a built-in Web Portal, and hands-free Windows laptop voice control.



## One-Click Web Flasher

Flash Wanda directly from **Google Chrome** or **Microsoft Edge** over USB-C—no ESP-IDF or Arduino IDE required:

1. Connect your **ESP32-S3 N16R8** to your PC with a USB-C data cable.
2. Open the live GitHub Pages Web Flasher link for this repository.
3. Click **Connect & Flash Wanda**, select the ESP32-S3 COM port, and wait for flashing to complete.
4. Let the board reboot. If no Wi-Fi is saved, wait **20 seconds** for Wanda to automatically open its setup hotspot, connect to it, and open `http://192.168.4.1` to enter your Wi-Fi credentials.
5. Once connected to Wi-Fi, open the IP address shown on the DeskPet screen in your browser to configure your AI keys, city/weather, brightness, Night Mode, and Laptop Bridge URL.

## Hardware Components (Bill of Materials)



| # | Component | Specification / Model | Role |
| :--- | :--- | :--- | :--- |
| 1 | **Microcontroller** | ESP32-S3 N16R8 (`YD-ESP32-23` / DevKitC-1, 16 MB Flash, 8 MB OPI PSRAM) | Main MCU, WakeNet9 DSP, LVGL UI, Wi-Fi & AI |
| 2 | **Touch Display** | 2.8" ILI9341 SPI TFT LCD (`320×240`) with XPT2046 / HR2046 resistive touch | 4-tab Dark Mode UI (`Pet`, `Weather`, `Focus`, `Chat`) |
| 3 | **Audio Amplifier** | MAX98357A I2S Class-D Mono Amplifier (3.2 W) | Drives speaker from digital I2S TX (`24 kHz`) |
| 4 | **Speaker** | 4 Ω 3 W enclosed mini cavity speaker | Voice replies & retro 8-bit sound effects |
| 5 | **Microphone** | INMP441 Omnidirectional I2S MEMS Microphone | Always-on `"Hey Wanda"` wake word & voice capture |
| 6 | **Touch Sensor** | TTP223B Capacitive Touch Module (active-high) | Head-petting sensor (rapid taps = Angry, 1s hold = Calm/Happy) |
| 7 | **Status LED** | WS2812B Addressable RGB LED (onboard or external) | Mood & voice-activity ambient glow |
| 8 | **Battery** | 3.7 V Li-Po pouch cell (or 1S 18650 cell, ≥ 1000 mAh) | Portable battery power |
| 9 | **Charging & Boost** | IP5306 1S Li-Po USB-C Charger & 5 V / 2.1 A Boost Module | Charges 3.7 V battery & outputs regulated 5 V rail |
| 10 | **Power Filtering** | 1000 µF electrolytic capacitor + 0.1 µF ceramic decoupling capacitors | Eliminates display flicker & speaker sag on current spikes |

## Wiring & Connection Diagram



### System Power & Data Flow

```mermaid
graph LR
    BAT["3.7V Li-Po / 18650 Battery"] --> IP["IP5306 Charger & 5V Boost"]
    IP -->|"5V + 1000uF Cap"| ESP["ESP32-S3 N16R8"]
    IP -->|"5V Rail (Shared GND)"| AMP["MAX98357A I2S Amp"]
    AMP --> SPK["4 Ohm 3W Speaker"]
    ESP -->|"SPI3 (GPIO 9-14, 21)"| LCD["2.8in ILI9341 LCD"]
    ESP -->|"SPI2 (GPIO 8, 15-18)"| TCH["XPT2046 Touch"]
    ESP -->|"I2S RX (GPIO 40-42)"| MIC["INMP441 I2S Mic"]
    ESP -->|"I2S TX (GPIO 4-6)"| AMP
    ESP -->|"GPIO 7"| TTP["TTP223B Pet Sensor"]
    ESP -->|"GPIO 48"| LED["WS2812B RGB LED"]
```

### Complete GPIO Pinout Tables

#### 1. ILI9341 2.8" SPI LCD (`SPI3_HOST`)

| LCD Pin | ESP32-S3 Pin | Notes |
| :--- | :--- | :--- |
| `VCC` | `3V3` | 3.3 V logic/power (`J1` open) |
| `GND` | `GND` | Common ground |
| `CS` | `GPIO 10` | SPI chip select |
| `RESET` | `GPIO 14` | Hardware reset |
| `DC / RS` | `GPIO 9` | Data / Command select |
| `SDI (MOSI)` | `GPIO 11` | SPI3 MOSI |
| `SCK` | `GPIO 12` | SPI3 clock (`40 MHz`) |
| `SDO (MISO)` | `GPIO 13` | SPI3 MISO |
| `LED` | `GPIO 21` | PWM backlight control (`PwmBacklight`) |

#### 2. XPT2046 Resistive Touch (`SPI2_HOST`)

| Touch Pin | ESP32-S3 Pin | Notes |
| :--- | :--- | :--- |
| `T_CLK` | `GPIO 15` | Dedicated SPI2 clock |
| `T_CS` | `GPIO 16` | Touch chip select |
| `T_DIN` | `GPIO 17` | Touch MOSI |
| `T_DO` | `GPIO 18` | Touch MISO |
| `T_IRQ` | `GPIO 8` | Touch interrupt |

#### 3. INMP441 I2S Microphone (Simplex I2S RX)

| INMP441 Pin | ESP32-S3 Pin | Notes |
| :--- | :--- | :--- |
| `VDD` | `3V3` | 3.3 V power |
| `GND` | `GND` | Common ground |
| `L/R` | `GND` | Selects left I2S channel |
| `WS` | `GPIO 42` | Word Select (`LRCLK`) |
| `SCK` | `GPIO 41` | Serial Clock (`BCLK`) |
| `SD` | `GPIO 40` | Serial Data (`DIN`) |

#### 4. MAX98357A I2S Amplifier & 4 Ω 3 W Speaker (Simplex I2S TX)

| MAX98357A Pin | Connection | Notes |
| :--- | :--- | :--- |
| `VIN` | `5V` (from IP5306) | Use 5 V rail for loud, clean audio without 3.3 V sag |
| `GND` | `GND` | Star-wired common ground |
| `BCLK` | `GPIO 4` | Bit clock |
| `LRC` | `GPIO 5` | Left/Right clock |
| `DIN` | `GPIO 6` | I2S audio data |
| `OUT+ / OUT-` | 4 Ω 3 W Speaker | Direct speaker terminal connection |

#### 5. Touch Petting Sensor & RGB LED

| Module | Module Pin | ESP32-S3 Pin | Notes |
| :--- | :--- | :--- | :--- |
| **TTP223B** | `VCC` / `GND` / `I/O` | `3V3` / `GND` / `GPIO 7` | Active-high petting sensor (never triggers chat) |
| **WS2812B** | `5V` / `GND` / `DIN` | `5V` / `GND` / `GPIO 48` | Mood & voice status RGB LED |

#### 6. Battery & IP5306 Power Stage

| Stage | Connection | Notes |
| :--- | :--- | :--- |
| **3.7 V Battery → IP5306** | `BAT+` → `B+`, `BAT-` → `B-` | Use a protected 1S Li-Po or 18650 cell |
| **IP5306 → 5 V Rail** | `5V OUT` → ESP32-S3 `5V` & MAX98357A `VIN` | Add a `1000 µF` electrolytic cap + `0.1 µF` ceramic cap across `5V` & `GND` |
| **Common Ground** | IP5306 `GND` ↔ ESP32-S3 `GND` ↔ all modules | Keep audio amp and LCD ground returns short to minimize noise |

> **Power Tip:** Always avoid wiring `GPIO 35`, `36`, or `37` on ESP32-S3 N16R8 boards—they are reserved internally for the 8 MB OPI PSRAM.

## Features Overview

- **Offline Wake Word:** Always-on WakeNet9 `"Hey Wanda"` detection.
- **Multi-AI Switching:** Switch seamlessly between **XiaoZhi** (daily assistant + native MCP laptop control), **Gemini**, and **Groq** (pure voice Q&A and conversation) from the Web Portal.
- **Windows Laptop Voice Control:** Pair with `wanda_pc_bridge.py` over local Wi-Fi to play YouTube / YouTube Music, control media & volume, launch apps, and read Windows 11 notifications.
- **4-Tab Dark Mode Touch UI (`320×240`):**
  - **Pet:** Animated expressive eyes, moods (`Normal`, `Happy`, `Sad`, `Angry`, `Sleep`), TTP223B petting & 1-second hold to calm, retro 8-bit SFX, and RGB LED sync.
  - **Weather:** Live weather via Open-Meteo or Google Weather API.
  - **Focus:** Pomodoro study timer, daily completed session tracker, and a Break-only Dino mini-game.
  - **Chat:** On-screen live voice transcript and AI status.
- **Smart Wi-Fi & Web Portal:** Dark-mode browser dashboard for API keys, city coordinates, brightness, Auto Night Mode, and automatic 20-second Wi-Fi-to-Hotspot fallback.
## Windows Laptop Voice Control (`wanda_pc_bridge.py`)

Control your Windows 10/11 laptop hands-free over local Wi-Fi using **XiaoZhi** mode—no `pip install` or extra packages required (uses Python 3 built-in libraries only).

### Supported Voice Commands
- **Play Music / Video:** *"Hey Wanda, play `<song>` on YouTube"* or *"play `<song>` on YouTube Music"*
- **Media & Volume:** *"Pause / play"*, *"Next track"*, *"Previous track"*, *"Volume up / down"*, *"Mute"*
- **Open Apps:** Chrome, Edge, VS Code, Spotify, YouTube, YouTube Music, Notepad, Calculator, File Explorer, Terminal, WhatsApp
- **Notifications:** *"Hey Wanda, check my laptop notifications"* (reads recent Windows toast notifications)

### Quick Setup
1. Download **`wanda_pc_bridge.py`** from this repository (for example, save it to `C:\wanda\wanda_pc_bridge.py`).
2. Make sure your laptop and DeskPet are on the **same Wi-Fi network**, then run:
   ```powershell
   python wanda_pc_bridge.py
   Click Allow if Windows Firewall prompts for local network access, and copy the printed URL (for example, http://192.168.x.x:8765).

Open your DeskPet Web Portal, paste that URL into Laptop Bridge URL, and save.
Optional: Run Silently on Windows Startup (No CMD Window)
Close the terminal running the script, open Windows Terminal (PowerShell) in the folder containing wanda_pc_bridge.py, and run once:
$pyw = (Get-Command pythonw).Source
$script = (Resolve-Path .\wanda_pc_bridge.py).Path
$startup = [Environment]::GetFolderPath('Startup')
$sc = (New-Object -ComObject WScript.Shell).CreateShortcut("$startup\WandaPCBridge.lnk")
$sc.TargetPath = $pyw$sc.Arguments = "`"$script`""
$sc.WorkingDirectory = (Split-Path$script)
$sc.WindowStyle = 7$sc.Save()
Start-Process -FilePath $pyw -ArgumentList "`"$script`"" -WorkingDirectory (Split-Path $script)
