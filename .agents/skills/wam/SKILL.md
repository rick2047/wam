---
name: wam
description: Codex adapter for WAM authoring, inspection, and revision tasks. Use for WAM or .wam requests, stylized game-ready models, supplied reference images, manual edit layers, or requested render views.
---

# Use WAM with Codex

Load the canonical [WAM authoring workflow](../../../skills/wam/SKILL.md) and
follow its task routes and completion criteria. This file defines only the
Codex execution seam.

Use `uv run wam-codex` for agent commands because it reserves stdout for
deterministic JSON. Read the returned JSON before inspecting the artifacts it
names.

```bash
uv run wam-codex compile model.wam
```

For a compile with explicitly selected views, pass them through unchanged:

```bash
uv run wam-codex compile model.wam \
  --views front,threequarter,side,threequarter_back,back,high:25:30
```
