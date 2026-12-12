# JARVIS Core V10.9 — Nemotron 3 Ultra integration

Base: top-level `jarvis-new` V10.8.5 source. This ZIP is a **source overlay**, not a fresh installation. It contains the upgraded source and UI, but intentionally excludes `.env`, `data/`, `.venv/`, the older nested `jarvis/` copy, and camera captures. Use the existing working root to preserve settings and history. Do not copy over the nested older copy.

## Windows upgrade

1. Stop JARVIS and back up your existing `jarvis-new` folder.
2. Extract this ZIP into the existing top-level folder containing `launcher.py`. Replace matching source files. Keep existing `.env`, `data/`, and virtual environment.
3. In VS Code PowerShell, activate your existing virtual environment if required (`.\.venv\Scripts\Activate.ps1`). Install/update core dependencies with `python -m pip install -r requirements.txt`.
4. Open https://build.nvidia.com/nvidia/nemotron-3-ultra-550b-a55b and generate an NVIDIA API key. Run `python setup_nvidia.py` and paste it at the hidden prompt. Do not paste it into a chat. Existing OpenAI and Spotify settings remain unchanged.
5. Run `python test_nvidia.py --live`. This sends a fixed public arithmetic question, requires NVIDIA (no fallback), and prints the actual provider if successful.
6. Run `python launcher.py dashboard --host 127.0.0.1 --port 5000` and open http://127.0.0.1:5000. Tools Console → AI Providers / Model Router displays provider, model, key presence and the latest text request outcome. A configured key is not proof of connectivity. Try a public question not covered by local knowledge, e.g. `ask jarvis compare Rust ownership and Python garbage collection`. Local answers still take precedence, so use the explicit probe to verify connectivity.

## Configuration

`setup_nvidia.py` changes only NVIDIA_API_KEY and JARVIS_AI_PROVIDER in `.env`. Edit the following settings if needed, then restart:

```dotenv
JARVIS_AI_PROVIDER=nvidia
JARVIS_NVIDIA_THINKING=1
JARVIS_OPENAI_FALLBACK=0
```

Modes: `nvidia` (NVIDIA text first), `openai` (OpenAI text), `auto` (NVIDIA if a key is configured, otherwise OpenAI), `offline` (no cloud text, legacy planning or vision). Set `JARVIS_OPENAI_FALLBACK=1` to permit OpenAI text fallback; this may incur charges. If you have an existing environment variable, it takes precedence over `.env`. NVIDIA uses the official hosted Chat Completions endpoint, not local GPU inference. Free trial limits and service availability apply.

Existing OpenAI vision and legacy action planner remain separate and may still call OpenAI when its key is configured and the mode is not offline. The NVIDIA text integration does not grant tool execution, camera access, or hardware permissions. No new hardware capabilities are enabled. NVIDIA never receives automatically attached memory, runtime summaries, project state, or camera images. OpenAI text reasoning likewise receives only explicit user text; automatic memory context has been removed. Private keyword / credential checks are conservative and incomplete; they can reject benign prompts and miss sensitive data. Never enter private company data, secrets, or personal records into cloud-bound requests. Existing explicit vision calls remain governed by the original app; the new privacy filter is not a comprehensive audit of all original cloud integrations. Existing local conversation logging remains unchanged.

## Validation

- 11 new provider tests passed with a mocked SDK (NVIDIA payload, output parsing, explicit provider, missing OpenAI key, privacy, fallback, vision separation, brain payload and health).
- 3 original core tests passed offline.
- Python compilation and dashboard JS syntax checks passed.
- Original and upgraded full smoke tests both report the same legacy memory-index failure; Flask is not installed in the validation environment. Dashboard rendering and Windows-specific hardware/voice integration were not live-tested here.
- No authenticated NVIDIA call was made. Run the live probe yourself after configuration. The package does not claim production acceptance.

To restore the previous version, stop JARVIS and restore the backed-up folder. Remove or change the two new NVIDIA settings if you preserve the updated `.env`.
