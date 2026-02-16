"""
midi_sampler/main.py
--------------------
Triggers MIDI notes across a keyboard range and captures each one
as a separate 24-bit WAV file via your computer's audio interface.
"""

import argparse
import os
import time

import mido
import sounddevice as sd
import soundfile as sf

# ----------------------------------------------------------------------------
# Constants
# ----------------------------------------------------------------------------

NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]

# Standard 88-key piano range
PIANO_LOW = 21   # A0
PIANO_HIGH = 108  # C8


# ----------------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------------

def midi_to_name(note: int) -> str:
    """Convert a MIDI note number to a human-readable name.

    Examples:
        21  → A0
        60  → C4
        108 → C8
    """
    name = NOTE_NAMES[note % 12]
    octave = (note // 12) - 1
    return f"{name}{octave}"


def list_devices() -> None:
    """Print all available MIDI output ports and audio input devices."""
    print("=== MIDI Output Ports ===")
    ports = mido.get_output_names()
    if ports:
        for i, p in enumerate(ports):
            print(f"  [{i}] {p}")
    else:
        print("  (none found — is your device connected?)")

    print("\n=== Audio Input Devices ===")
    devices = sd.query_devices()
    default_in = sd.default.device[0]
    for i, d in enumerate(devices):
        if d["max_input_channels"] > 0:
            marker = " ← default" if i == default_in else ""
            print(
                f"  [{i}] {d['name']}  "
                f"({d['max_input_channels']}ch in @ {int(d['default_samplerate'])}Hz)"
                f"{marker}"
            )


# ----------------------------------------------------------------------------
# Core sampler
# ----------------------------------------------------------------------------

def record_midi_notes(
    *,
    midi_port_name: str,
    audio_device: int | None,
    output_dir: str,
    start_note: int,
    end_note: int,
    interval: int,
    velocity: int,
    note_duration: float,
    release_tail: float,
    pre_roll: float,
    sample_rate: int,
    channels: int,
) -> None:
    """Capture each note in the specified range as an individual WAV file.

    Args:
        midi_port_name: Exact name of the MIDI output port.
        audio_device:   sounddevice input device index, or None for system default.
        output_dir:     Directory where WAV files will be written.
        start_note:     Lowest MIDI note number to capture.
        end_note:       Highest MIDI note number to capture (inclusive).
        interval:       Step size in semitones (1 = every note, 12 = every octave).
        velocity:       MIDI note velocity (1–127).
        note_duration:  Seconds to hold the note on.
        release_tail:   Seconds to record after note off (captures decay/reverb).
        pre_roll:       Silent buffer at the start of each file.
        sample_rate:    Audio sample rate in Hz.
        channels:       Number of channels to record (1=mono, 2=stereo).
    """
    os.makedirs(output_dir, exist_ok=True)

    notes = list(range(start_note, end_note + 1, interval))
    total_duration = pre_roll + note_duration + release_tail
    total_frames = int(total_duration * sample_rate)

    print(f"\nOutput directory : {os.path.abspath(output_dir)}")
    print(f"MIDI port        : {midi_port_name}")
    print(f"Audio device     : {audio_device if audio_device is not None else 'system default'}")
    print(
        f"Range            : {midi_to_name(start_note)} ({start_note}) "
        f"→ {midi_to_name(end_note)} ({end_note})"
    )
    print(f"Interval         : {interval} semitone(s)")
    print(f"Velocity         : {velocity}")
    print(
        f"Timing           : {pre_roll}s pre-roll  +  {note_duration}s hold  "
        f"+  {release_tail}s tail  =  {total_duration:.2f}s per note"
    )
    print(f"Notes to capture : {len(notes)}")
    print(f"Est. total time  : {len(notes) * total_duration / 60:.1f} minutes\n")

    input("Press Enter to start  (Ctrl+C to abort)...\n")

    with mido.open_output(midi_port_name) as port:
        for i, note in enumerate(notes, 1):
            note_name = midi_to_name(note)
            # Zero-pad note number so filenames sort correctly in any browser/DAW
            filename = os.path.join(output_dir, f"{note:03d}_{note_name}.wav")

            print(f"[{i:>3}/{len(notes)}]  {note_name:<4}  (MIDI {note:>3})  … ", end="", flush=True)

            # Start recording BEFORE sending note-on so the attack is never clipped.
            recording = sd.rec(
                frames=total_frames,
                samplerate=sample_rate,
                channels=channels,
                dtype="float32",
                device=audio_device,
                blocking=False,
            )

            time.sleep(pre_roll)        # silent buffer at file head
            port.send(mido.Message("note_on", note=note, velocity=velocity))
            time.sleep(note_duration)
            port.send(mido.Message("note_off", note=note, velocity=0))
            time.sleep(release_tail)    # capture decay / reverb tail
            sd.wait()                   # ensure the buffer is fully flushed

            sf.write(filename, recording, sample_rate, subtype="PCM_24")
            print(f"saved  →  {filename}")

    print("\n✓  All notes captured.")


# ----------------------------------------------------------------------------
# CLI
# ----------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="midi-sampler",
        description=(
            "Trigger MIDI notes across an 88-key range and capture each one "
            "as a 24-bit WAV file via your audio interface."
        ),
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )

    parser.add_argument(
        "--list-devices",
        action="store_true",
        help="Print available MIDI ports and audio input devices, then exit.",
    )

    # Connection
    parser.add_argument(
        "--midi-port",
        type=str,
        default=None,
        metavar="NAME",
        help="Exact name of the MIDI output port to use (see --list-devices).",
    )
    parser.add_argument(
        "--audio-device",
        type=int,
        default=None,
        metavar="INDEX",
        help="Audio input device index (see --list-devices). Omit to use system default.",
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default="samples",
        metavar="DIR",
        help="Folder where WAV files will be saved.",
    )

    # Note range & stepping
    parser.add_argument(
        "--start-note",
        type=int,
        default=PIANO_LOW,
        metavar="MIDI_NUM",
        help=f"Lowest MIDI note to capture ({PIANO_LOW} = A0, lowest key on a standard piano).",
    )
    parser.add_argument(
        "--end-note",
        type=int,
        default=PIANO_HIGH,
        metavar="MIDI_NUM",
        help=f"Highest MIDI note to capture ({PIANO_HIGH} = C8, highest key on a standard piano).",
    )
    parser.add_argument(
        "--interval",
        type=int,
        default=1,
        metavar="SEMITONES",
        help="Step size in semitones. 1 = every note, 3 = every minor third, 12 = every octave.",
    )

    # Playback / recording timing
    parser.add_argument(
        "--velocity",
        type=int,
        default=80,
        metavar="1-127",
        help="MIDI note velocity.",
    )
    parser.add_argument(
        "--note-duration",
        type=float,
        default=2.0,
        metavar="SECONDS",
        help="How long to hold each note on.",
    )
    parser.add_argument(
        "--release-tail",
        type=float,
        default=1.5,
        metavar="SECONDS",
        help="Extra seconds to record after note off (reverb / decay tail).",
    )
    parser.add_argument(
        "--pre-roll",
        type=float,
        default=0.1,
        metavar="SECONDS",
        help="Silent buffer at the start of each file to avoid a clipped attack.",
    )

    # Audio format
    parser.add_argument(
        "--sample-rate",
        type=int,
        default=44100,
        metavar="HZ",
        help="Recording sample rate.",
    )
    parser.add_argument(
        "--channels",
        type=int,
        default=2,
        choices=[1, 2],
        help="Number of audio channels to record (1=mono, 2=stereo).",
    )

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    if args.list_devices:
        list_devices()
        return

    if args.midi_port is None:
        ports = mido.get_output_names()
        if not ports:
            print("No MIDI output ports found. Connect your device and try again.")
            return
        print("No --midi-port specified. Available ports:\n")
        for p in ports:
            print(f"  {p}")
        print('\nRe-run with:  midi-sampler --midi-port "<port name>"')
        return

    record_midi_notes(
        midi_port_name=args.midi_port,
        audio_device=args.audio_device,
        output_dir=args.output_dir,
        start_note=args.start_note,
        end_note=args.end_note,
        interval=args.interval,
        velocity=args.velocity,
        note_duration=args.note_duration,
        release_tail=args.release_tail,
        pre_roll=args.pre_roll,
        sample_rate=args.sample_rate,
        channels=args.channels,
    )


if __name__ == "__main__":
    main()
