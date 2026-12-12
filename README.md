# Agent-Video Toolchain

Everything lives on F: (C: is full). Always launch via the scripts below, or run `source env.sh` in Git Bash first.

## Layout
| Path | Contents |
|---|---|
| `OpenMontage/` | Agent-driven video production (Python 3.12 venv in `.venv`, Remotion, HyperFrames) |
| `openreel-video/` | OpenReel editor: web app + desktop app (desktop provides MCP) |
| `runtime/` | uv-managed Python, pnpm/deno/uv-tool executables (`runtime/bin` is on the user PATH) |
| `.cache/` | uv / pip / npm / pnpm / HF / torch / puppeteer / electron / deno caches |
| `models/piper/` | Piper TTS voices (zh_CN-huayan-medium, en_US-lessac-medium) |
| `appdata/@openreel/` | OpenReel desktop userData (C:\Users\lenovo\AppData\Roaming\@openreel is a junction to here) |
| `tmp/` | Temp files (used only by the launchers/env.sh) |

## Launchers
- `start-openmontage.cmd`: starts Claude Code in OpenMontage with the venv activated; then describe the video you want
- `start-openreel-web.cmd`: browser editor at http://localhost:5173
- `start-openreel-desktop.cmd`: desktop app (Settings → MCP shows the token and config)

## Local changes to OpenMontage (keep them when you `git pull`)
- `tools/__init__.py`: prepends the venv's Scripts directory to PATH so piper/manim/yt-dlp are found without activating the venv
- `tools/audio/piper_tts.py`: reads `PIPER_MODELS_DIR` to locate voice models
- Pinned `av<16` in the venv (faster-whisper 1.2.1 is incompatible with PyAV 19)

## Setup note
`env.cmd` / `env.sh` are git-ignored (they may hold local paths and keys). Copy `env.example.cmd` to `env.cmd` and edit `AV` before using the `start-*.cmd` launchers. `OpenMontage/` and `openreel-video/` are separate clones and are not part of this repo.
