# PDDL GUI

A desktop GUI for editing PDDL domain and problem files and running them through
[FF (Fast Forward)](https://fai.cs.uni-saarland.de/hoffmann/ff.html) or Metric-FF.

Available in: [English](README.md) · [Español](README.es.md) · [Català](README.ca.md)

## Features

- Tabbed PDDL editor built on QScintilla with PDDL syntax highlighting
- Matching-parenthesis highlighting, auto-closing `(`, and a paren-balance indicator
- Autocompletion of PDDL keywords (`Ctrl+Space`, toggle in View → Autocompletion)
- Section-tinted highlighting for predicates, functions, actions, objects, init and metric
- Find and replace in the editor (`Ctrl+F` / `Ctrl+H`, with regular expressions,
  whole words, case sensitivity and wrap-around)
- Syntax checking on save: structure, sections, actions, expressions, plus
  domain/problem cross-checks (domain name, undeclared predicates, arity mismatches)
- Runs FF or Metric-FF asynchronously (`ff -o domain.pddl -f problem.pddl`) in a temp
  directory and captures the output
- Planner output panel with raw and formatted views (plan-step table, length, time, cost)
- Menu entries to configure each planner's path, switch between them, and save the
  planner output (Markdown, text or JSON)
- English, Spanish and Catalan interface (View → Language)
- Light and dark themes (View → Theme), remembered between sessions
- Remembers the window geometry and the last used directory between sessions
- Restores the open tabs from the previous session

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

The tests cover the PDDL parser/validator, domain/problem cross-checking, the FF
output parser and the translation catalogs; they do not need a Qt display.

## Localization

The interface is available in English (default), Spanish and Catalan. Choose a
language under **View → Language** (or leave *System default*); the change applies
after restarting the application. Any `es_*` locale uses the Spanish catalog and any
`ca_*` locale uses the Catalan one.

Translations use gettext catalogs in `src/pddl_gui/locale/` (Qt's own `qtbase_es` /
`qtbase_ca` translations are loaded for standard dialogs). After adding or changing
translated strings:

```bash
pybabel extract -F babel.cfg -o src/pddl_gui/locale/pddl_gui.pot src/
pybabel update -i src/pddl_gui/locale/pddl_gui.pot -d src/pddl_gui/locale
# edit src/pddl_gui/locale/{es,ca}/LC_MESSAGES/pddl_gui.po
pybabel compile -D pddl_gui -d src/pddl_gui/locale
```

The compiled `.mo` files are generated, not committed, and are bundled into the
wheel by `[tool.setuptools.package-data]`.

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
To have bumpver commit, tag and push the bump automatically, set `commit = true`,
`tag = true` and optionally `push = true` in `[tool.bumpver]`.

## Building and publishing to PyPI

```bash
pybabel compile -D pddl_gui -d src/pddl_gui/locale   # bundle translations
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
├─ app.py                 entry point, language/translator setup
├─ main_window.py         menus, tabs, docks, save/validate/run workflow
├─ editor.py              PddlEditor (QScintilla widget)
├─ find_replace_dialog.py find/replace dialog
├─ lexer.py               PDDL syntax highlighting
├─ i18n.py                gettext helpers and language resolution
├─ planner.py             QProcess-based FF / Metric-FF runner
├─ output_panel.py        raw/formatted output + save
├─ settings.py            QSettings (planner paths, active planner, language, window state, session, timeout)
├─ theme.py               light/dark color themes
├─ locale/                gettext catalogs (pddl_gui.pot, es/, ca/)
└─ pddl/                  Qt-free tokenizer, parser, validator, completion vocabulary, FF output parser
babel.cfg                 gettext extraction mapping
resources/examples/       sample gripper domain and problem
tests/                    pytest suite
```

## License

This project is released under the GNU General Public License v3.0 or later
(GPL-3.0-or-later), matching the GPL-licensed PyQt6 dependency. See [LICENSE](LICENSE).
If you hold a commercial Qt license, you can relicense the project accordingly.
