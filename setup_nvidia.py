"""Run from the existing JARVIS root. Never prints the API key."""
from pathlib import Path
from getpass import getpass
from dotenv import set_key


def main():
    path = Path(__file__).resolve().with_name('.env')
    key = getpass('NVIDIA API key (hidden): ').strip()
    if not key or any(c.isspace() for c in key):
        raise SystemExit('Invalid or empty key; no settings changed.')
    path.touch(exist_ok=True)
    set_key(str(path), 'NVIDIA_API_KEY', key)
    set_key(str(path), 'JARVIS_AI_PROVIDER', 'nvidia')
    print('NVIDIA configured. Existing OpenAI/Spotify/hardware settings preserved. Restart JARVIS.')

if __name__ == '__main__':
    main()
