# WAM repository guidance

For any character, creature, prop, rig, animation, reference-image, or `.wam`
task, load `.agents/skills/wam/SKILL.md`. It selects the required task route;
do not recreate its workflow here.

## Repository rules

- Use `uv run` for every project command. From the repository root, set up with
  `uv sync --locked`.
- Run `uv run python tests/run_all.py` for the complete script-style suite.
- Colours enter as sRGB hex and remain linear internally. Keep conversion in
  `wam/color.py`; new sRGB consumers encode only at their output edge.
- Preserve historical `.gltf`, viewer HTML, and sheet outputs when changing
  render behavior.
- Publish a generated model only with explicit user consent. For publishing
  work, read [docs/policies/publishing.md](docs/policies/publishing.md) first.
