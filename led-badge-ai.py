#!/usr/bin/env python3
# -*- encoding: utf-8 -*-
#
# led-badge-ai.py — AI-powered message generator for the LED name badge.
#
# Usage:
#   python led-badge-ai.py [PROMPT] [--flash | --no-flash]
#
# If PROMPT is omitted the script asks interactively.
# OPENAI_API_KEY must be set (or placed in a .env file in the working directory).

import argparse
import json
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

SCRIPT_DIR = Path(__file__).parent
BADGE_SCRIPT = SCRIPT_DIR / "led-badge-11x44.py"
EXAMPLES_FILE = SCRIPT_DIR / "examples.md"

BUILTIN_ICONS = [
    "happy", "happy2", "heart", "HEART", "heart2", "HEART2",
    "fablab", "bicycle", "bicycle_r", "owncloud",
]

MODES = {
    0: "scroll-left",
    1: "scroll-right",
    2: "scroll-up",
    3: "scroll-down",
    4: "still-centered",
    5: "animation",
    6: "drop-down",
    7: "curtain",
    8: "laser",
}

SYSTEM_PROMPT = """\
You control a small 11×44-pixel LED name badge. Your job is to turn the user's
prompt into an eye-catching sequence of messages for the badge.

Rules:
- Return ONLY a JSON object — no markdown, no prose.
- "messages": array of 1–8 short strings. Each string can embed built-in icons
  by surrounding the icon name with colons, e.g. ":heart2:" or ":happy:".
  Available icons: {icons}. Don't use others!
- "speed": array of integers 1–8 (one per message; 8 = fastest scroll).
- "mode": array of integers 0–8 per message:
    0=scroll-left, 1=scroll-right, 2=scroll-up, 3=scroll-down,
    4=still-centered, 5=animation, 6=drop-down, 7=curtain, 8=laser.
- "blink": array of 0 or 1 per message (1 = blinking).
- "ants": array of 0 or 1 per message (1 = animated marching-ants border).
- "brightness": one of 25, 50, 75, or 100 (percent).

Constraints:
- All arrays must have the same length as "messages".
- Prefer vivid, playful content that matches the user's topic/mood.
- Use different modes/speeds across messages for visual variety.
- Keep individual message strings short enough to read comfortably on a tiny display.
- Feel free to enrich the topic: add related words, emoji-like icons, slogans.
- Only use the mentioned predefined icons – the use of others will result in an error.
""".format(icons=", ".join(f":{n}:" for n in BUILTIN_ICONS))


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def build_command(data: dict) -> str:
    """Convert the AI JSON response into a portable led-badge-11x44.py invocation string.

    The returned command uses 'python led-badge-11x44.py' for readability (e.g. in
    examples.md). flash_badge() replaces the interpreter with sys.executable so the
    correct venv Python is used at execution time.
    """
    messages = data["messages"]
    n = len(messages)

    def csv(values):
        return ",".join(str(v) for v in values)

    parts = ["python", "led-badge-11x44.py"]

    brightness = data.get("brightness", 100)
    if brightness != 100:
        parts += ["-B", str(brightness)]

    modes = data.get("mode", [0] * n)
    parts += ["-m", csv(modes)]

    speeds = data.get("speed", [4] * n)
    parts += ["-s", csv(speeds)]

    blinks = data.get("blink", [0] * n)
    if any(blinks):
        parts += ["-b", csv(blinks)]

    ants = data.get("ants", [0] * n)
    if any(ants):
        parts += ["-a", csv(ants)]

    for msg in messages:
        parts.append(msg)

    return " ".join(shlex.quote(p) for p in parts)


def ask_openai(client: OpenAI, prompt: str) -> dict:
    response = client.chat.completions.create(
        model="gpt-4o",
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        temperature=0.9,
    )
    raw = response.choices[0].message.content
    return json.loads(raw)


def append_to_examples(prompt: str, command: str) -> None:
    with EXAMPLES_FILE.open("a", encoding="utf-8") as f:
        f.write(f"\n# {prompt}\n{command}\n")


def flash_badge(command: str) -> int:
    """Run the badge command as a subprocess and return its exit code.

    Replaces the leading 'python' token with sys.executable so the correct
    venv Python is always used, regardless of how the script is invoked.
    """
    args = shlex.split(command)
    if args and args[0] == "python":
        args[0] = sys.executable
    # Resolve the script path relative to this file's directory.
    if len(args) > 1 and not os.path.isabs(args[1]):
        args[1] = str(SCRIPT_DIR / args[1])
    result = subprocess.run(args, cwd=str(SCRIPT_DIR))
    return result.returncode


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def parse_args():
    parser = argparse.ArgumentParser(
        description="Generate LED badge messages from an AI prompt and optionally flash the badge.",
    )
    parser.add_argument(
        "prompt",
        nargs="?",
        default=None,
        help="Natural-language prompt describing what to display. "
             "If omitted, the script asks interactively.",
    )
    flash_group = parser.add_mutually_exclusive_group()
    flash_group.add_argument(
        "--flash",
        action="store_true",
        default=False,
        help="Flash the badge immediately without asking.",
    )
    flash_group.add_argument(
        "--no-flash",
        action="store_true",
        default=False,
        help="Print the command but do not flash.",
    )
    return parser.parse_args()


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    load_dotenv()

    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        print("Error: OPENAI_API_KEY is not set. Add it to your environment or a .env file.", file=sys.stderr)
        sys.exit(1)

    print(SYSTEM_PROMPT)

    args = parse_args()

    prompt = args.prompt
    if not prompt:
        try:
            prompt = input("Prompt: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nAborted.", file=sys.stderr)
            sys.exit(0)
        if not prompt:
            print("Error: empty prompt.", file=sys.stderr)
            sys.exit(1)

    print(f"\n🤖  Generating badge content for: {prompt!r}\n")

    client = OpenAI(api_key=api_key)

    try:
        data = ask_openai(client, prompt)
    except Exception as exc:
        print(f"Error calling OpenAI: {exc}", file=sys.stderr)
        sys.exit(1)

    command = build_command(data)

    print("Generated command:\n")
    print(f"  {command}\n")

    append_to_examples(prompt, command)
    print(f"(Appended to {EXAMPLES_FILE.name})\n")

    if args.flash:
        do_flash = True
    elif args.no_flash:
        do_flash = False
    else:
        try:
            answer = input("Flash badge now? [y/N] ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            answer = ""
        do_flash = answer in ("y", "yes")

    if do_flash:
        print("Flashing…")
        rc = flash_badge(command)
        if rc != 0:
            print(f"Warning: badge command exited with code {rc}.", file=sys.stderr)
    else:
        print("Skipped flashing.")


if __name__ == "__main__":
    main()
