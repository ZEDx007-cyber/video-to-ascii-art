"""
Video -> moving ASCII art.

Put your clip beside this file and name it video.mp4, then run:

    py ascii_video.py

By default it plays the ASCII art in the VS Code terminal.

Useful options:
    py ascii_video.py --mode save
    py ascii_video.py --mode terminal --width 100
    py ascii_video.py --mode save --color
    py ascii_video.py my_clip.mp4 --mode both --width 140
    py ascii_video.py --invert

Install the libraries once with:
    py -m pip install -r requirements.txt
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import time
from pathlib import Path

try:
    import cv2
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    print("Missing libraries. Run this in the VS Code terminal first:")
    print("    py -m pip install opencv-python Pillow numpy")
    raise SystemExit(1)


# Sparse -> dense. Bright pixels get dense characters on a black background.
DEFAULT_CHARS = " .:'-,;i1tfLCG08%@"
SCRIPT_DIR = Path(__file__).resolve().parent


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Convert an MP4 into moving ASCII art.")
    parser.add_argument(
        "input",
        nargs="?",
        default=str(SCRIPT_DIR / "video.mp4"),
        help="Input video (default: video.mp4 beside this script)",
    )
    parser.add_argument(
        "-o",
        "--output",
        default=str(SCRIPT_DIR / "ascii_output.mp4"),
        help="Saved ASCII video (default: ascii_output.mp4 beside this script)",
    )
    parser.add_argument(
        "--mode",
        choices=["terminal", "save", "both"],
        help="Where to show the ASCII art (default: terminal).",
    )
    parser.add_argument(
        "--width",
        type=int,
        help="ASCII width in characters. Terminal mode auto-fits if omitted; "
        "saved video defaults to 120.",
    )
    parser.add_argument("--color", action="store_true", help="Use the video's colours.")
    parser.add_argument(
        "--invert",
        action="store_true",
        help="Invert brightness (try this if the result looks like a negative).",
    )
    parser.add_argument(
        "--horizontal",
        action="store_true",
        help="Rotate the input 90 degrees for a landscape output.",
    )
    parser.add_argument(
        "--chars",
        default=DEFAULT_CHARS,
        help=f"Characters from sparse to dense "
        f"(default: {DEFAULT_CHARS.replace('%', '%%')!r})",
    )
    return parser.parse_args()


def fit_terminal_width(video_w: int, video_h: int, requested: int | None) -> int:
    if requested:
        return max(20, requested)
    terminal = shutil.get_terminal_size(fallback=(120, 40))
    # A terminal character is roughly twice as tall as it is wide.
    char_aspect = 0.5
    max_rows = max(10, terminal.lines - 2)
    width_for_height = int(max_rows / ((video_h / video_w) * char_aspect))
    return max(20, min(terminal.columns - 1, width_for_height, 180))


def rows_for_width(video_w: int, video_h: int, cols: int, char_aspect: float) -> int:
    return max(1, int(cols * (video_h / video_w) * char_aspect))


def frame_to_ascii(
    frame: np.ndarray,
    cols: int,
    rows: int,
    chars: str,
    invert: bool,
) -> tuple[list[str], np.ndarray]:
    """Return ASCII lines plus the small colour frame (for --color)."""
    small_colour = cv2.resize(frame, (cols, rows), interpolation=cv2.INTER_AREA)
    gray = cv2.cvtColor(small_colour, cv2.COLOR_BGR2GRAY).astype(np.float32)

    # Stretch contrast so eyes, brows and shadows separate from skin/background.
    low, high = np.percentile(gray, (2, 98))
    if high > low:
        gray = np.clip((gray - low) * 255.0 / (high - low), 0, 255)
    gray = 255.0 * (gray / 255.0) ** 1.15
    if invert:
        gray = 255.0 - gray

    indexes = (gray / 256.0 * len(chars)).astype(np.int32)
    indexes = np.clip(indexes, 0, len(chars) - 1)
    char_array = np.array(list(chars), dtype="<U1")[indexes]
    lines = ["".join(row) for row in char_array]
    return lines, small_colour


def load_font(size: int = 16) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        r"C:\Windows\Fonts\consola.ttf",  # Consolas on Windows
        r"C:\Windows\Fonts\cour.ttf",  # Courier New on Windows
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
        "/System/Library/Fonts/Menlo.ttc",
    ]
    for candidate in candidates:
        if Path(candidate).exists():
            return ImageFont.truetype(candidate, size)
    return ImageFont.load_default()


class VideoSaver:
    def __init__(self, output: Path, cols: int, rows: int, fps: float, colour: bool):
        self.output = output
        self.colour = colour
        self.font = load_font(16)
        bbox = self.font.getbbox("M")
        self.cell_w = max(1, bbox[2] - bbox[0])
        self.cell_h = 18
        self.size = (cols * self.cell_w, rows * self.cell_h)
        # H.264 first for easy playback; MPEG-4 as a fallback.
        self.writer = None
        self.temp_output = output.with_name(output.stem + "_silent.mp4")
        for codec in ("avc1", "mp4v"):
            writer = cv2.VideoWriter(
                str(self.temp_output),
                cv2.VideoWriter_fourcc(*codec),
                fps,
                self.size,
            )
            if writer.isOpened():
                self.writer = writer
                break
            writer.release()
        if self.writer is None:
            raise RuntimeError(f"Could not create the output video: {output}")

    def write(self, lines: list[str], small_colour: np.ndarray) -> None:
        image = Image.new("RGB", self.size, "black")
        draw = ImageDraw.Draw(image)
        if not self.colour:
            for y, line in enumerate(lines):
                draw.text((0, y * self.cell_h), line, font=self.font, fill="white")
        else:
            # Group neighbouring characters with the same rounded colour
            # so coloured rendering stays reasonably fast.
            rgb = cv2.cvtColor(small_colour, cv2.COLOR_BGR2RGB)
            quantized = (rgb // 32 * 32).astype(np.uint8)
            for y, line in enumerate(lines):
                x = 0
                while x < len(line):
                    colour = tuple(int(v) for v in quantized[y, x])
                    end = x + 1
                    while end < len(line) and tuple(
                        int(v) for v in quantized[y, end]
                    ) == colour:
                        end += 1
                    draw.text(
                        (x * self.cell_w, y * self.cell_h),
                        line[x:end],
                        font=self.font,
                        fill=colour,
                    )
                    x = end
        self.writer.write(cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR))

    def finish(self, source: Path) -> None:
        self.writer.release()
        # OpenCV writes silent video. If ffmpeg is available, copy the
        # original audio across; otherwise keep the silent ASCII video.
        ffmpeg = shutil.which("ffmpeg")
        if ffmpeg:
            result = subprocess.run(
                [
                    ffmpeg,
                    "-y",
                    "-v",
                    "error",
                    "-i",
                    str(self.temp_output),
                    "-i",
                    str(source),
                    "-map",
                    "0:v:0",
                    "-map",
                    "1:a?",
                    "-c",
                    "copy",
                    "-shortest",
                    str(self.output),
                ],
                check=False,
            )
            if result.returncode == 0 and self.output.exists():
                self.temp_output.unlink(missing_ok=True)
                return
        self.temp_output.replace(self.output)


def terminal_text(lines: list[str], small_colour: np.ndarray, colour: bool) -> str:
    if not colour:
        return "\n".join(lines)
    rgb = cv2.cvtColor(small_colour, cv2.COLOR_BGR2RGB)
    rendered_rows = []
    for y, line in enumerate(lines):
        parts = []
        for x, char in enumerate(line):
            r, g, b = (int(v) for v in rgb[y, x])
            parts.append(f"\033[38;2;{r};{g};{b}m{char}")
        rendered_rows.append("".join(parts) + "\033[0m")
    return "\n".join(rendered_rows)


def main() -> int:
    args = parse_args()
    input_path = Path(args.input).expanduser()
    if not input_path.is_absolute() and not input_path.exists():
        beside_script = SCRIPT_DIR / input_path
        if beside_script.exists():
            input_path = beside_script
    if not input_path.exists():
        print(f"Video not found: {input_path}")
        print("Put your clip in the same folder as ascii_video.py and name it video.mp4.")
        return 1
    if len(args.chars) < 2:
        print("--chars needs at least two characters.")
        return 1

    mode = args.mode or "terminal"
    capture = cv2.VideoCapture(str(input_path))
    if not capture.isOpened():
        print(f"Could not open this video: {input_path}")
        return 1

    video_w = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
    video_h = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = capture.get(cv2.CAP_PROP_FPS) or 30.0
    total_frames = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
    if video_w <= 0 or video_h <= 0:
        print("Could not read the video size.")
        capture.release()
        return 1

    display_w, display_h = video_w, video_h
    if args.horizontal:
        display_w, display_h = video_h, video_w

    if mode == "terminal":
        cols = fit_terminal_width(display_w, display_h, args.width)
        rows = rows_for_width(display_w, display_h, cols, char_aspect=0.5)
        saver = None
    else:
        cols = max(20, args.width or 120)
        # Saved characters are about 9 x 18 pixels with the chosen font.
        rows = rows_for_width(display_w, display_h, cols, char_aspect=0.5)
        saver = VideoSaver(Path(args.output), cols, rows, fps, args.color)
        if mode == "both":
            # The terminal gets the same ASCII grid; maximise the VS Code
            # terminal or reduce --width if lines wrap on your screen.
            pass

    print(f"Input : {input_path.name} ({video_w}x{video_h}, {fps:.0f} fps)")
    print(f"ASCII : {cols} x {rows} characters")
    if saver:
        print(f"Output: {args.output}")
    if mode in ("terminal", "both"):
        print("Playing... press Ctrl+C to stop.")
        time.sleep(0.5)
        sys.stdout.write("\033[2J\033[H\033[?25l")  # clear screen, hide cursor

    frame_number = 0
    started = time.perf_counter()
    try:
        while True:
            ok, frame = capture.read()
            if not ok:
                break
            if args.horizontal:
                frame = cv2.rotate(frame, cv2.ROTATE_90_COUNTERCLOCKWISE)
            lines, small_colour = frame_to_ascii(
                frame, cols, rows, args.chars, args.invert
            )
            if saver:
                saver.write(lines, small_colour)
            if mode in ("terminal", "both"):
                sys.stdout.write("\033[H")  # move to top-left
                sys.stdout.write(terminal_text(lines, small_colour, args.color))
                sys.stdout.flush()
                # Keep playback close to the original frame rate.
                target = started + (frame_number + 1) / fps
                delay = target - time.perf_counter()
                if delay > 0:
                    time.sleep(delay)
            frame_number += 1
            if mode == "save" and total_frames and frame_number % 30 == 0:
                print(f"\rConverting... {frame_number}/{total_frames} frames", end="")
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        capture.release()
        if mode in ("terminal", "both"):
            sys.stdout.write("\033[?25h\n")  # show cursor again
        if saver:
            saver.finish(input_path)
            print(f"\nSaved: {args.output}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
