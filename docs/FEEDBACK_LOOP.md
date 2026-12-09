# AnimeForge feedback loop

The goal is to improve the editor with real, reproducible feedback rather than add features blindly.

## How to report an issue

When something fails or feels awkward, send:

1. **What you tried** — the action or workflow.
2. **What you expected** — what should have happened.
3. **What happened instead** — include the exact message if there is one.
4. **How to repeat it** — the shortest sequence of clicks/keys that reproduces it.
5. **Environment** — Windows version, browser and approximate RAM/device class.
6. **Project sample** — only attach a copy if it contains no private work you do not want to share.

For a design suggestion, include the task you are trying to complete and why the current workflow slows you down.

## How each improvement is handled

1. Reproduce the report or mark it as unverified if it cannot be reproduced.
2. Decide whether it is a bug, usability problem, performance issue or feature request.
3. Write a small acceptance test before changing the code.
4. Implement one coherent change without silently changing project-file compatibility.
5. Run Python tests and JavaScript syntax checks; perform browser/device testing when available.
6. Update the changelog and roadmap, package a small update and state anything that remains untested.
7. Re-check the changed workflow with the user.
8. When image references are involved, test import, reopen, local recovery, undo/redo, hide/lock/move/flip and confirm guides do not leak into exports.

## Suggested feedback message

```text
AnimeForge version:
Device / RAM:
Windows / browser:
What I tried:
What I expected:
What happened:
Steps to reproduce:
Screenshot or project sample (optional):
Suggested improvement (optional):
```

## Principles

- Do not collect telemetry by default.
- Do not upload project files automatically.
- Keep local drafts on the user's device.
- Keep AI optional and disclose when an operation uses a paid or remote provider.
- Treat every AI edit as an undoable project change.
- Keep API keys out of project files, logs and exported archives.
