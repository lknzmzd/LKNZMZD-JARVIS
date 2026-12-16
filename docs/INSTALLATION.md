# Installation and configuration

## First run

Use the Windows CMD commands in the [README](../README.md). Python 3.12 is the recommended baseline, especially for optional packages. On other platforms use `python3 -m venv .venv`, `source .venv/bin/activate`, and `cp .env.example .env`. Hardware and voice support vary by OS.

`python set_operator_pin.py` creates the first owner on a clean installation. On an existing installation it changes an existing account's credential and revokes that account's sessions. Use a unique passphrase. The public edition disables login with old unsalted PIN hashes; rotate legacy credentials locally. Do not copy someone else's runtime data into a fresh clone.

## NVIDIA text

1. Obtain a developer API key from https://build.nvidia.com/.
2. Run `python setup_nvidia.py` and enter the key at the hidden prompt.
3. Run `python test_nvidia.py --live` to verify the configured provider.

Do not commit `.env`. Provider model availability, costs and limits can change.

## Optional camera vision

Install `python -m pip install opencv-python`. Verify the webcam locally. Run `python setup_nvidia_vision.py` only if you consent to cloud processing. Then run `python test_nvidia_vision.py --model super --activate` to test with a synthetic image and save the working model. Restart JARVIS. Disable NVIDIA camera analysis using `python setup_nvidia_vision.py --disable`. Other legacy camera routes are separate; review them before use.

## Optional local inference

Install Ollama separately and download a local model compatible with your hardware. Configure `JARVIS_OLLAMA_MODEL` in `.env`, use a loopback-only Ollama server without remote forwarding, and choose Local Ollama Only. Do not assume other JARVIS routes are offline merely because Ollama is installed.

## Existing installations

Stop JARVIS, back up `.env` and `data/` outside the repository, and upgrade source files separately. Do not delete the database. Test on a copy before upgrading an active installation; restore source and data together on rollback. Keep hardware disabled and simulation enabled unless separately validated.

## Troubleshooting

- `python launcher.py doctor` and `python launcher.py health`: runtime diagnostics.
- Camera timeout: test with a synthetic image before capturing any real frame.
- No owner login: run the local credential utility; no demo PIN is supported in the public package.
- Missing optional module: install only the relevant optional dependency from `requirements-optional.txt`.
- Dashboard: restart the process and hard-refresh your browser. Bind to localhost only.

## V10.47 readiness and personal database backup

Run `python -m pip check` and `python deployment.py check`. Use the [deployment acceptance guide](releases/v10/V10_47_DEPLOYMENT.md) for private SQLite snapshot and recovery staging. This is supplementary to your full private configuration/runtime backup, not a replacement.

## V11.0 RC1 startup

The supported dashboard CLI reads literal .env defaults before importing runtime modules; process environment wins. Use literal safety flag values, simulation enabled, hardware/door unlock/servo disabled and dangerous-action confirmation enabled. The launcher uses the repository root as its working directory. Imports or other entry points are not covered by the dashboard startup guard. See [release acceptance](releases/v11/V11_0_RC1.md).

## RC3 upgrade

Stop all JARVIS processes before updating; existing account credentials remain. Sign in again after upgrade. The old operator_sessions.json file is ignored but remains private; never commit or restore it into an older executable release. The new auth_sessions.sqlite3 is intentionally excluded from personal recovery staging.
