#!/usr/bin/env python3
"""Generate a countdown timer MP4 video for embedding in Keynote."""

import argparse
import subprocess
import sys
import os
import tempfile
from PIL import Image, ImageDraw, ImageFont


def parse_duration(s):
    """Parse duration string like '5:00', '2:30', or '90' into total seconds."""
    if ":" in s:
        parts = s.split(":")
        if len(parts) == 2:
            return int(parts[0]) * 60 + int(parts[1])
        elif len(parts) == 3:
            return int(parts[0]) * 3600 + int(parts[1]) * 60 + int(parts[2])
    return int(s)


def format_time(seconds):
    """Format seconds as MM:SS."""
    m, s = divmod(seconds, 60)
    return f"{m:02d}:{s:02d}"


def get_font(size):
    """Get a monospace font, falling back gracefully."""
    font_paths = [
        "/System/Library/Fonts/Menlo.ttc",
        "/System/Library/Fonts/SFMono-Regular.otf",
        "/System/Library/Fonts/Courier.dfont",
    ]
    for path in font_paths:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                continue
    return ImageFont.load_default()


def generate_timer(total_seconds, bg_color, fg_color, output_dir):
    """Generate a countdown timer video."""
    label = f"{total_seconds // 60}m{total_seconds % 60:02d}s"
    output_file = os.path.join(output_dir, f"timer_{label}.mp4")
    width, height = 400, 200
    font = get_font(100)

    print(f"Generating {format_time(total_seconds)} countdown timer...")

    with tempfile.TemporaryDirectory() as tmpdir:
        # Generate one PNG per second
        for i in range(total_seconds + 1):
            remaining = total_seconds - i
            text = format_time(remaining)

            img = Image.new("RGB", (width, height), bg_color)
            draw = ImageDraw.Draw(img)
            bbox = draw.textbbox((0, 0), text, font=font)
            tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
            x = (width - tw) // 2 - bbox[0]
            y = (height - th) // 2 - bbox[1]
            draw.text((x, y), text, fill=fg_color, font=font)

            frame_path = os.path.join(tmpdir, f"frame_{i:05d}.png")
            img.save(frame_path)

        # Stitch frames into video with ffmpeg (1 fps input, 30 fps output for smooth playback)
        cmd = [
            "ffmpeg", "-y",
            "-framerate", "1",
            "-i", os.path.join(tmpdir, "frame_%05d.png"),
            "-c:v", "libx264",
            "-r", "30",
            "-pix_fmt", "yuv420p",
            output_file,
        ]

        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            print("ffmpeg error:", result.stderr, file=sys.stderr)
            sys.exit(1)

    print(f"Done! Output: {output_file}")
    print(f"\nTo use in Keynote:")
    print(f"  1. Drag '{os.path.basename(output_file)}' onto your slide")
    print(f"  2. Resize and position as needed")
    print(f"  3. In present mode, click the video to play/pause")


def main():
    parser = argparse.ArgumentParser(description="Generate countdown timer videos for Keynote")
    parser.add_argument("duration", help="Duration as MM:SS or total seconds (e.g., 5:00 or 300)")
    parser.add_argument("--bg", default="black", help="Background color (default: black)")
    parser.add_argument("--fg", default="white", help="Text color (default: white)")
    parser.add_argument("-o", "--output-dir", default=".", help="Output directory (default: current)")
    args = parser.parse_args()

    total_seconds = parse_duration(args.duration)
    if total_seconds <= 0:
        print("Duration must be positive", file=sys.stderr)
        sys.exit(1)

    generate_timer(total_seconds, args.bg, args.fg, args.output_dir)


if __name__ == "__main__":
    main()
