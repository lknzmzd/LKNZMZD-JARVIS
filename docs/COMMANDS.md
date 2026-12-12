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
