---
name: wam
description: Author, inspect, and revise WAM low-poly characters, creatures, props, rigs, animations, or .wam files. Use for WAM requests, stylized game-ready models, supplied reference images, manual edit layers, model sets, zones, cinematics, or publishing a generated model.
---

# WAM authoring workflow

Resolve the repository root from this skill. In a checkout, use
`git rev-parse --show-toplevel`. Run commands from that root with `uv run`; set
up first with `uv sync --locked`.

## Task routes

Read only the route material needed for the request before authoring.

| Task | Load |
| --- | --- |
| Create or edit a `.wam` model | [WAM language reference](../../docs/reference/wam-language.md) and [common mistakes](../../docs/guides/common-mistakes.md) |
| Work from one or more supplied images | [Reference-image guide](../../docs/guides/reference-images.md) |
| Apply or review a `.wamedit.json` layer | [Manual edit layers](../../docs/guides/manual-edits.md) |
| Compose a `.wamset` or author a zone | The matching sections of the [WAM language reference](../../docs/reference/wam-language.md) |
| Stage a `.cine` sequence | [Cinematic reference](../../docs/reference/cinematic.md) |
| Publish or offer publication of a finished model | [Publishing policy](../../docs/policies/publishing.md) |

## Default loop

1. State the creature or prop, its silhouette, palette, proportions, and one
   signature feature before creating geometry. When the brief is underspecified,
   ask for direction or offer `uv run python dice.py -n 5`.
2. Author named, relative decisions. Add `checks` with each meaningful feature;
   use relational placement instead of hand-derived coordinate math.
3. Compile. The host adapter chooses its structured command; otherwise use
   `uv run wam model.wam`. Read every lint and `info:` line.
4. Inspect `_views.json` and every listed PNG. Use the sheet to locate a
   problem, then measure it; use `uv run python scripts/silhouette.py model.wam`
   to judge the smallest silhouette row.
5. Revise the source or explicit edit layer, then repeat the compile and review
   loop. Render animation strips for every authored gait or action.

## Completion criteria

A model is ready only when all applicable conditions hold:

- The requested source and every required `checks` assertion compile cleanly;
  diagnostics have been read and resolved or deliberately explained.
- Every manifest-listed view has been inspected, and the silhouette reads at
  thumbnail size.
- Each supplied-image requirement is recorded as geometry, colour, or an
  explicit omission, and each chosen item has been reviewed against its source.
- Each animation has a rendered strip and no unintended folds, clipping, or
  still motion.
- The generated `*.html` viewer is handed over. Publishing follows the policy
  only when the user asks or accepts the policy's explicit offer.

Keep new lessons in the relevant guide only when a measured failure establishes
a durable authoring rule.
