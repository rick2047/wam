# WAM

WAM is a text language and compiler for LLM-authored low-poly models. It turns
readable mesh, skeleton, material, and animation source into glTF, multi-view
PNG renders, and a self-contained interactive viewer.

This is an independent fork of [elliottdehn/wam](https://github.com/elliottdehn/wam).
It retains the upstream MIT license while its tooling and workflow evolve here.

## Quick start

Install [uv](https://docs.astral.sh/uv/getting-started/installation/), then
synchronize the locked project once:

```bash
uv sync --locked
```

Use `uv run` for every project command:

```bash
uv run wam mymodel.wam                 # compile, render, export glTF and viewer
uv run wam mymodel.wam --anim walk --frames 6
uv run wam-codex compile mymodel.wam   # structured JSON for agent workflows
```

Each compile writes a glTF, individual PNG views, a contact sheet, a
`*_views.json` manifest, a texture atlas when applicable, viewer data, and a
self-contained `out/<name>.html` viewer. Inspect the individual views listed in
the manifest; hand over the HTML viewer after review.

## Documentation

- [Documentation index](docs/README.md)
- [WAM language, model sets, and zones](docs/reference/wam-language.md)
- [Cinematic staging and camera reference](docs/reference/cinematic.md)
- [Reference-image workflow](docs/guides/reference-images.md)
- [Manual edit layers and viewer workflow](docs/guides/manual-edits.md)
- [Common authoring mistakes](docs/guides/common-mistakes.md)
- [Publishing and consent policy](docs/policies/publishing.md)

## Agents

`AGENTS.md` routes WAM tasks to the repository skill. Codex uses
`.agents/skills/wam/SKILL.md`; other hosts use `skills/wam/SKILL.md` as the
canonical workflow.

## Project

- `wam/` contains the compiler, renderer, exporters, and grammar modules.
- `viewer/` contains the template used to generate self-contained viewers.
- `tests/` contains the script-style regression suite.

Run the complete suite with:

```bash
uv run python tests/run_all.py
```

Historical fork changes and audit records remain in
[CHANGELOG.md](CHANGELOG.md) and [Audits/](Audits/). The project is licensed
under [MIT](LICENSE).
