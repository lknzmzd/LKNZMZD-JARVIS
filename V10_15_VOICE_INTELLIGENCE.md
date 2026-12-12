# V10.15 — Voice Intelligence (candidate)

## Changes

- Dashboard microphone requests now create editable drafts rather than executing transcripts.
- Sign-in and per-capture cloud audio consent are required. Browser recognition may send audio to its provider; the Python fallback sends it to Google.
- Six selectable recognition languages: English, German, Turkish, Azerbaijani, Russian and Chinese. Availability depends on the speech provider.
- Local Ollama mode disables dashboard dictation because recognition may use the cloud.
- The Python dictation endpoint returns a transcript only, rejects unauthenticated or unconsented requests, bounds capture settings, rejects concurrent captures in the same process, and avoids automatic command routing.
- Stale browser transcripts are discarded when the operator, conversation, mode or input draft changes.
- Read / stop plays the latest displayed assistant reply using a matching voice marked local by the browser. No automatic reply playback or remote voice fallback.
- NVIDIA reasoning and vision, memory, and V10.14 local workflows are retained.

## Verification

The local V10.13 public archive plus the new voice changes passed 100 Python tests (88 existing and 12 new). The V10.14 workflow suite was not rerun as part of that archive-based test. Eleven mocked browser scenarios passed in Node; Python compilation and JavaScript syntax checks passed. The six changed source/test files were verified against the corresponding published GitHub blob hashes after aligning the dashboard and template with V10.14.

Actual Flask integration, Windows microphone drivers, provider transcription, installed system voices and small-screen layout still need live acceptance. The legacy CLI voice loop has not been redesigned; these guarantees are limited to dashboard dictation. The browser's local voice flag is not an independent privacy audit.

## Acceptance

1. Start the dashboard and sign in.
2. Select a voice language and Auto / Commands or Cloud Chat Only.
3. Click DICTATE and decline consent; no microphone capture should start.
4. Click DICTATE again, consent, and speak a harmless sentence. Confirm that it appears in the editable input and is not submitted automatically.
5. Edit and send the draft; verify the normal answer.
6. Click Read / stop. A matching installed local voice should read the reply, or the UI should report no matching voice.
7. In Local Ollama mode, dictation should be disabled.
8. Verify existing memory, camera and local workflow behavior.

Do not expose the dashboard publicly or dictate confidential material. Cloud audio capture is distinct from cloud text context preferences.
