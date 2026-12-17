# PDDL GUI

A desktop GUI for editing PDDL domain and problem files and running them through
[FF (Fast Forward)](https://fai.cs.uni-saarland.de/hoffmann/ff.html) or Metric-FF.

## Features

- Tabbed PDDL editor built on QScintilla with PDDL syntax highlighting
- Matching-parenthesis highlighting, auto-closing `(`, and a paren-balance indicator
- Syntax checking on save: structure, sections, actions, expressions, plus
  domain/problem cross-checks (domain name, undeclared predicates, arity mismatches)
- Runs FF or Metric-FF asynchronously (`ff -o domain.pddl -f problem.pddl`) in a temp
  directory and captures the output
- Planner output panel with raw and formatted views (plan-step table, length, time, cost)
- Menu entries to configure each planner's path, switch between them, and save the
  planner output (Markdown, text or JSON)

## Requirements

- Python 3.10+
- PyQt6 and PyQt6-QScintilla
- An `ff` executable (configure its path in the app)

## Install and run

```bash
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -e ".[dev]"
.venv/bin/pddl-gui
```

or run it as a module:

```bash
PYTHONPATH=src .venv/bin/python -m pddl_gui
```

## Usage

1. Open `resources/examples/gripper/domain.pddl` and `problem.pddl` (File → Open…).
2. Set the planner paths with **Planner → Configure FF Planner Path…** and
   **Planner → Configure Metric-FF Planner Path…** (for example
   `/home/user/.local/bin/ff`).
3. Choose the planner with **Planner → Use Planner → FF** or **Metric-FF** (the active
   one is shown in the status bar).
4. Press **Planner → Run Planner** (`Ctrl+R`).
5. Inspect the output in the **Planner Output** dock and save it with
   **Planner → Save Planner Output…** (`Ctrl+E`).

Saving a file runs the syntax check first. If there are errors, the file is only written
after you confirm with *Save anyway*; diagnostics are shown in the **Diagnostics** dock
and underlined in the editor.

## Tests

```bash
.venv/bin/python -m pytest
```

The tests cover the PDDL parser/validator, domain/problem cross-checking and the FF
output parser; they do not need a Qt display.

## Versioning

The version lives in `pyproject.toml` and `src/pddl_gui/__init__.py` and is managed with
[bumpver](https://github.com/mgangste7/bumpver):

```bash
.venv/bin/bumpver show
.venv/bin/bumpver update --patch --dry   # preview the change
.venv/bin/bumpver update --patch         # 0.1.0 -> 0.1.1
.venv/bin/bumpver update --minor         # 0.1.1 -> 0.2.0
.venv/bin/bumpver update --major         # 0.2.0 -> 1.0.0
.venv/bin/bumpver update --set-version 1.0.0
```

`bumpver update` rewrites every version location listed in `[tool.bumpver.file_patterns]`.
Once the project is a git repository, set `commit = true`, `tag = true` and optionally
`push = true` in `[tool.bumpver]` to commit and tag the bump automatically.

## Building and publishing to PyPI

```bash
uv build                          # wheel + sdist in dist/
.venv/bin/twine check dist/*
.venv/bin/twine upload dist/*      # or: uv publish
```

Credentials can come from a PyPI API token (`TWINE_USERNAME=__token__`,
`TWINE_PASSWORD=pypi-...`) or `~/.pypirc`. The GitHub Actions workflow in
`.github/workflows/publish.yml` publishes on `v*` tags using PyPI trusted publishing.

## Project layout

```
src/pddl_gui/
├─ app.py                 entry point
├─ main_window.py         menus, tabs, docks, save/validate/run workflow
├─ editor.py              PddlEditor (QScintilla widget)
├─ lexer.py               PDDL syntax highlighting
├─ planner.py             QProcess-based FF / Metric-FF runner
├─ output_panel.py        raw/formatted output + save
├─ settings.py            QSettings (planner paths, active planner, timeout)
└─ pddl/                  Qt-free tokenizer, parser, validator, FF output parser
resources/examples/       sample gripper domain and problem
tests/                    pytest suite
```

## License

This project is released under the GNU General Public License v3.0 or later
(GPL-3.0-or-later), matching the GPL-licensed PyQt6 dependency. See [LICENSE](LICENSE).
If you hold a commercial Qt license, you can relicense the project accordingly.
