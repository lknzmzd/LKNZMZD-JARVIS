# Jarvis Core V10.8.5 — Smart QA / OpenAI Routing Hotfix

This patch prevents general questions such as `who is Charles Dickens` from being sent to Wikipedia/web tools.

Changed files:

- `dashboard.py`
- `planner.py`
- `tool_intelligence.py`
- `smoke_test.py`

What changed:

- General questions now route to `agent_brain.think()` before utility/web tools.
- If `OPENAI_API_KEY` is configured, the brain uses the OpenAI API for questions not covered by local knowledge.
- Explicit commands such as `search web for ...`, `wikipedia ...`, `open website ...`, `calculate ...`, and `generate password ...` still use tools.
- Tool intelligence no longer treats `who is` / `what is` as automatic Wikipedia triggers.
- Smoke test now checks that `who is Charles Dickens` routes to brain/OpenAI instead of Wikipedia.

After replacing files, restart the dashboard and test:

```powershell
python smoke_test.py
python launcher.py dashboard --host 127.0.0.1 --port 5000
```

Dashboard command tests:

- `who is Charles Dickens`
- `what is quantum computing`
- `explain recursion`
- `search web for Charles Dickens`
- `wikipedia Charles Dickens`

The first three should use Jarvis brain/OpenAI. The last two intentionally use browser/web tools.
