"""Explicit real API probe; uses only a fixed public test prompt."""
import argparse
from assistant import assistant_status, ask_text, last_text_provider


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--live', action='store_true', help='Send a public test prompt to NVIDIA')
    args = parser.parse_args()
    status = assistant_status()
    print('Provider:', status['preferred_provider'], '| NVIDIA key configured:', status['has_nvidia_api_key'])
    if not args.live:
        print('No network call made. Use --live to test NVIDIA.')
        return 0
    try:
        print(ask_text('What is 17 times 19? Answer with the number and a short explanation.', provider='nvidia'))
        print('Actual provider:', last_text_provider())
        return 0 if last_text_provider() == 'nvidia' else 1
    except RuntimeError as exc:
        print(str(exc))
        return 1

if __name__ == '__main__':
    raise SystemExit(main())
