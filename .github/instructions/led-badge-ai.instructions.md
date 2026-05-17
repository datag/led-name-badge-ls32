---
applyTo: "led-badge-ai.py"
---

# Copilot Instructions — `led-badge-ai.py`

## Purpose
`led-badge-ai.py` is an AI-powered front-end for `led-badge-11x44.py`.
It accepts a natural-language prompt, calls OpenAI to generate badge content,
and produces a ready-to-run `led-badge-11x44.py` invocation.

## Project context
- **Hardware**: 11×44 LED name badge (USB-HID, `idVendor=0416 idProduct=5020`)
- **Badge script**: `led-badge-11x44.py` (thin wrapper around `lednamebadge.py`)
- **Venv**: `./venv/` — activate with `. ./venv/bin/activate`
- **Key deps in venv**: `openai`, `python-dotenv`, `pyhidapi`, `pyusb`, `pillow`
- **API key**: `OPENAI_API_KEY` from environment or `.env` (loaded via `python-dotenv`)

## Badge CLI reference (for AI prompt construction)
```
python led-badge-11x44.py [OPTIONS] MESSAGE [MESSAGE ...]
```
| Option | Values | Notes |
|--------|--------|-------|
| `-B`   | 25, 50, 75, 100 | Brightness % |
| `-m`   | 0–8 per message | 0=scroll-left 1=scroll-right 2=scroll-up 3=scroll-down 4=still-centered 5=animation 6=drop-down 7=curtain 8=laser |
| `-s`   | 1–8 per message | Scroll speed (8 = fastest) |
| `-b`   | 0/1 per message | Blink |
| `-a`   | 0/1 per message | Animated ants border |

Up to **8 messages** per invocation. Per-message options are comma-separated.

### Built-in icons (embed with surrounding colons)
`:happy:` `:happy2:` `:heart:` `:HEART:` `:heart2:` `:HEART2:`
`:fablab:` `:bicycle:` `:bicycle_r:` `:owncloud:`

Images can be embedded too: `:path/to/image.png:`

## AI response schema (JSON object)
```jsonc
{
  "messages":   ["string", ...],   // 1–8 items; may embed icons like ":heart2:"
  "speed":      [1..8, ...],       // one per message
  "mode":       [0..8, ...],       // one per message
  "blink":      [0|1, ...],        // one per message
  "ants":       [0|1, ...],        // one per message
  "brightness": 25 | 50 | 75 | 100
}
```
All arrays must be the same length as `messages`.

## System prompt guidelines
- Tell the model it controls a tiny 11×44-pixel display.
- Instruct it to **enrich** the user's topic: related words, icons, slogans.
- Encourage variety: different modes and speeds across messages.
- Keep individual message strings short (they scroll across ~44 pixels).
- Require JSON-only output (no prose, no markdown).

## Code conventions
- **`build_command(data)`** → portable string starting with `python led-badge-11x44.py …`
  Used for display output and appending to `examples.md`.
- **`flash_badge(command)`** → replaces the leading `python` token with `sys.executable`
  and resolves `led-badge-11x44.py` relative to `SCRIPT_DIR` before `subprocess.run`.
- **`append_to_examples(prompt, command)`** writes to `examples.md`:
  blank line + `# <prompt>` + command line.

## Examples file (`examples.md`)
Each AI-generated run appends:
```
# <original user prompt>
python led-badge-11x44.py -B 75 -m 0,6 -s 6,4 …
```
This file is committed to the repo and serves as a human-readable log of past invocations.

## Flash behaviour
| Flag | Behaviour |
|------|-----------|
| `--flash` | Execute immediately, no prompt |
| `--no-flash` | Print command only |
| _(none)_ | Interactive `[y/N]` prompt |

## When extending this script
- If adding new badge options, update both the system prompt in `SYSTEM_PROMPT` and
  the JSON-to-CLI translation in `build_command`.
- Prefer OpenAI **structured outputs** (`response_format={"type": "json_object"}`) to
  avoid parsing ambiguity; switch to `response_format={"type": "json_schema", ...}` if
  stricter validation is needed.
- Keep `build_command` output portable (`python led-badge-11x44.py`, no absolute paths)
  so examples remain readable across machines.
- Test with `--no-flash` to iterate on prompts without touching the badge hardware.
