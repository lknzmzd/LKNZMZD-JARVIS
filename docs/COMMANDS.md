# Example commands

Use Auto / Commands mode while signed in for local memory actions.

```text
Who am I?
Remember that I prefer concise answers.
Recall: concise
Show personal memory
Personal memory status
Remember that I left my screwdriver on the table.
Where is my screwdriver?
Remember that I left my screwdriver in the drawer.
Fact history: 2
Remember profile: project | JARVIS
Profile: project
Remember relation: JARVIS | uses | Nemotron
Memory graph: JARVIS
Search memory: Nemotron
```

Use the actual fact ID shown by your installation. `forget fact: ID` deletes a personal fact and its stored revisions, not all external copies. Saved locations are last reported, not live tracked locations.

Optional cloud conversation context and response style (each requires explicit enablement):

```text
enable conversation history
enable cloud conversation context
enable response preferences
response preference status
pause cloud context for this conversation
conversation privacy status
disable response preferences
```

Cloud Chat Only streams eligible text responses without hardware actions. Local Ollama Only requires a configured local model. For camera descriptions use an explicit camera question after configuring and consenting to vision; avoid confidential material.

## Local tool workflows (V10.14 candidate)

Sign in and select Auto / commands. Use explicit commands:

```text
tool workflow help
tool workflow plan: system; disk; time
tool workflow run: system; disk; time
tool workflow run: calculate 17*19; calculate $prev/2; time
tool workflow run: calculate 1/0; time
```

Preview never invokes tools. Run validates all steps before starting; a failed step skips remaining steps. `$prev` references only the immediately preceding calculation. Maximum six steps. Battery requires optional psutil and OS support. This workflow path never sends input to cloud providers or invokes hardware, camera, file changes or shell commands. Existing command paths are separate and have not undergone a complete security audit.
