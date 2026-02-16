# midi-sampler

A command-line tool that triggers MIDI notes across a keyboard range and captures each one as an individual 24-bit WAV file via your computer's audio interface. Useful for building sample libraries, instrument patches, or any workflow that needs systematically recorded single notes.

---

## Requirements

- Python 3.10 or later
- [uv](https://docs.astral.sh/uv/) package manager
- A MIDI-capable instrument or synthesizer connected to your computer
- An audio interface with the instrument's output routed to an input channel

---

## Installation

### 1. Install uv (if you haven't already)

```bash
# macOS / Linux
curl -LsSf https://astral.sh/uv/install.sh | sh

# Windows (PowerShell)
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

### 2. Clone and set up the project

```bash
git clone <your-repo-url>
cd midi-sampler

# Create a virtual environment and install all dependencies in one step
uv sync
```

### 3. Activate the environment (optional)

```bash
# macOS / Linux
source .venv/bin/activate

# Windows
.venv\Scripts\activate
```

Once activated, the `midi-sampler` command is available directly. Without activating, prefix every command with `uv run`.

---

## Usage

### Step 1 — List your devices

Find the exact names of your MIDI port and audio input device:

```bash
uv run midi-sampler --list-devices
```

Example output:

```
=== MIDI Output Ports ===
  [0] Arturia MiniLab mkII
  [1] IAC Driver Bus 1

=== Audio Input Devices ===
  [0] Built-in Microphone  (2ch in @ 44100Hz)
  [2] Scarlett 2i2 USB  (2ch in @ 48000Hz) ← default
```

### Step 2 — Run a capture

Substitute the port name and device index from the output above:

```bash
uv run midi-sampler \
  --midi-port "Arturia MiniLab mkII" \
  --audio-device 2
```

This will capture all 88 notes (A0–C8, every semitone) at velocity 80, holding each note for 2 seconds with a 1.5-second release tail. Files are saved to a `samples/` folder in your current directory.

---

## All Options

| Flag | Default | Description |
|------|---------|-------------|
| `--list-devices` | — | Print MIDI ports and audio devices, then exit |
| `--midi-port NAME` | required | Exact MIDI output port name |
| `--audio-device INDEX` | system default | Audio input device index |
| `--output-dir DIR` | `samples` | Folder to save WAV files into |
| `--start-note MIDI_NUM` | `21` (A0) | Lowest note to capture |
| `--end-note MIDI_NUM` | `108` (C8) | Highest note to capture |
| `--interval SEMITONES` | `1` | Step size (1=every note, 12=every octave) |
| `--velocity 1-127` | `80` | MIDI note velocity |
| `--note-duration SECONDS` | `2.0` | How long to hold each note on |
| `--release-tail SECONDS` | `1.5` | Extra recording time after note off |
| `--pre-roll SECONDS` | `0.1` | Silent buffer before note on |
| `--sample-rate HZ` | `44100` | Recording sample rate |
| `--channels 1\|2` | `2` | Mono or stereo |

---

## Example Recipes

**Quick test — one note per octave:**
```bash
uv run midi-sampler --midi-port "Your Port" --audio-device 2 --interval 12
```

**Piano with long sustain pedal tail:**
```bash
uv run midi-sampler \
  --midi-port "Your Port" \
  --audio-device 2 \
  --note-duration 4.0 \
  --release-tail 4.0
```

**Dry synth patch, every third, mono recording:**
```bash
uv run midi-sampler \
  --midi-port "Your Port" \
  --audio-device 2 \
  --interval 3 \
  --note-duration 1.5 \
  --release-tail 0.5 \
  --channels 1
```

**High velocity layer (ff) into a separate folder:**
```bash
uv run midi-sampler \
  --midi-port "Your Port" \
  --audio-device 2 \
  --velocity 120 \
  --output-dir samples_ff
```

---

## Output Files

Files are saved as **24-bit PCM WAV**, named with a zero-padded MIDI note number followed by the note name so they sort correctly in any file browser or DAW:

```
samples/
├── 021_A0.wav
├── 022_A#0.wav
├── 023_B0.wav
├── 024_C1.wav
  ...
├── 107_B7.wav
└── 108_C8.wav
```

---

## MIDI Note Reference

| Note | MIDI # | Description |
|------|--------|-------------|
| A0   | 21     | Lowest key on a standard 88-key piano |
| C4   | 60     | Middle C |
| A4   | 69     | Concert pitch (440 Hz) |
| C8   | 108    | Highest key on a standard 88-key piano |

---

## Project Structure

```
midi-sampler/
├── src/
│   └── midi_sampler/
│       ├── __init__.py
│       └── main.py          # All CLI and recording logic
├── pyproject.toml           # uv / hatchling project config
├── .gitignore
└── README.md
```

---

## Development

To add dependencies or work on the project:

```bash
# Add a new dependency
uv add some-package

# Run without activating the venv
uv run midi-sampler --list-devices

# Run the module directly during development
uv run python -m midi_sampler.main --list-devices
```

---

## License

MIT
