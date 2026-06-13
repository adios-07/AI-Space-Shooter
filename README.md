# Edge AI Space Shooter

A space shooter game where the AI plays itself — trained on a PC, running live on a microcontroller.

---

## What This Is

An Arduino runs a Space Shooter game on a tiny OLED screen. An STM32 microcontroller watches the game state over UART and controls the player using a neural network trained entirely in Python. No cloud, no GPU at runtime — just a 72MHz chip doing matrix math.

The training uses **EGGROLL** (Evolution Guided General Optimization via Low-rank Learning), an evolutionary algorithm that never needs backpropagation. The trained weights get exported as a C header file and flashed directly to the STM32.

---

## How It Works

```
PC trains NN in Python simulation
        ↓
Weights exported to C header file
        ↓
STM32 receives game state from Arduino over UART
        ↓
STM32 runs forward pass, sends back controls
        ↓
Arduino moves player and fires
```

---

## Project Structure

```
Space_Shooter/          — STM32 CubeIDE project (ai_brain.c, main.c, nn_weights.h)
space_shooter_adv/      — Arduino sketch (game engine, OLED rendering, serial bridge)
Digital_Twin/           — Python training environment
    game_file.py        — Gymnasium environment (mirrors Arduino physics exactly)
    NN.py               — Neural network definition (6 → 32 → 16 → 6)
    training_loop.py    — EGGROLL training loop
    evaluate.py         — Test trained weights in simulation
    export_weights.py   — Convert .pth to C header file
    requirements.txt    — Python dependencies
```

---

## Hardware

| Part | Role |
|------|------|
| Arduino Uno | Game engine, OLED display, serial bridge |
| STM32F103 Bluepill | AI inference, edge deployment |
| 128×64 OLED (SH1106) | Display |
| Rotary encoder | Manual player input (overridden by AI) |

**STM32 ↔ Arduino UART:**
```
STM32 PA9  (TX) → Arduino Pin 0 (RX)
STM32 PA10 (RX) → Arduino Pin 1 (TX)
GND             → GND  (required)
```

**OLED (SH1106 128×64) ↔ Arduino I2C:**
```
OLED SDA → Arduino A4
OLED SCL → Arduino A5
OLED VCC → 5V
OLED GND → GND
```

Note: Disconnect STM32 TX/RX from Arduino pins 0/1 before flashing Arduino firmware, as they share the USB programmer.

---

## Serial Protocol

Arduino sends a 19-byte binary packet every frame (30fps) at 115200 baud:

| Bytes | Content |
|-------|---------|
| 0 | Sync byte `0xFF` |
| 1 | Player X |
| 2–11 | 5 enemies (X, Y each) |
| 12 | Bullet flag |
| 13–18 | 3 bullets (X, Y each) |

All data bytes are masked to 7-bit so `0xFF` is always unique as a sync marker. `Y = 0` means inactive (sentinel value).

STM32 replies with ASCII: `encoder_val;button_pulse\r\n`

---

## Neural Network

- **Input (6):** player_x, closest enemy x/y, bullet_flag, closest bullet x/y — all normalised to [0, 1]
- **Hidden:** 32 → 16 neurons, ReLU activation
- **Output (6):** discrete actions (left/stay/right × fire/no-fire)
- **Inference:** pure C float32 matrix multiply with ping-pong buffers, no dependencies

---

## Python Setup

```bash
cd Digital_Twin
pip install -r requirements.txt
```

**Train:**
```bash
python training_loop.py
```

**Evaluate trained weights:**
```bash
python evaluate.py
```

**Export to C:**
```bash
python export_weights.py
# outputs nn_weights.h → copy to Space_Shooter/Core/Inc/
```

---

## Key Design Decisions

- **Binary packet over ASCII** — 19 bytes vs ~60+ bytes, well within 380 byte/frame budget at 115200 baud
- **Closest enemy only** — reduces observation from 18 to 6 inputs, dramatically improved training convergence
- **EGGROLL not backprop** — only needs forward passes, making the same C inference code work for both training evaluation and deployment
- **float32 weights** — STM32F103 has no FPU but the 6→32→16→6 network is small enough (~5KB) that software float is fast enough at 30fps

---
