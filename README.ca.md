# PDDL GUI

Una interfície gràfica d'escriptori per editar fitxers de domini i problema PDDL i
executar-los amb [FF (Fast Forward)](https://fai.cs.uni-saarland.de/hoffmann/ff.html) o
Metric-FF.

Disponible en: [English](README.md) · [Español](README.es.md) · [Català](README.ca.md)

## Característiques

- Editor PDDL amb pestanyes basat en QScintilla i ressaltat de sintaxi PDDL
- Ressaltat de parèntesis coincidents, tancament automàtic de `(` i indicador d'equilibri
  de parèntesis
- Autocompletat de paraules clau PDDL
  (`Ctrl+Espai`, s'activa o desactiva a Visualitza → Autocompletat)
- Ressaltat amb fons tintat per secció per a predicats, funcions, accions, objectes,
  init i metric
- Cerca i substitueix a l'editor (`Ctrl+F` / `Ctrl+H`, amb expressions regulars, paraules
  senceres, distinció de majúscules i cerca circular)
- Comprovació de sintaxi en desar: estructura, seccions, accions, expressions i
  comprovacions creuades entre domini i problema (nom del domini, predicats no
  declarats, discrepàncies d'aritat)
- Executa FF o Metric-FF de forma asíncrona (`ff -o domain.pddl -f problem.pddl`) en un
  directori temporal i captura la sortida
- Tauler de sortida del planificador amb vistes sense format i amb format (taula de
  passos del pla, longitud, temps, cost)
- Entrades de menú per configurar el camí de cada planificador, canviar entre ells i
  desar la sortida del planificador (Markdown, text o JSON)
- Interfície en anglès, espanyol i català (Visualitza → Idioma)
- Temes clar i fosc (Visualitza → Tema), recordats entre sessions
- Recorda la geometria de la finestra i l'últim directori usat entre sessions
- Restaura les pestanyes obertes de la sessió anterior

## Requisits

- Python 3.10+
- PyQt6 i PyQt6-QScintilla
- Un executable `ff` (configureu-ne el camí a l'aplicació)

## Instal·lació i execució

```bash
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -e ".[dev]"
.venv/bin/pddl-gui
```

o executeu-lo com a mòdul:

```bash
PYTHONPATH=src .venv/bin/python -m pddl_gui
```

## Ús

1. Obriu `resources/examples/gripper/domain.pddl` i `problem.pddl` (Fitxer → Obre…).
2. Configureu els camins dels planificadors amb **Planificador → Configura el camí del
   planificador FF…** i **Planificador → Configura el camí del planificador Metric-FF…**
   (per exemple `/home/user/.local/bin/ff`).
3. Trieu el planificador amb **Planificador → Usa el planificador → FF** o **Metric-FF**
   (l'actiu es mostra a la barra d'estat).
4. Premeu **Planificador → Executa el planificador** (`Ctrl+R`).
5. Reviseu la sortida al tauler **Sortida del planificador** i deseu-la amb
   **Planificador → Desa la sortida del planificador…** (`Ctrl+E`).

En desar un fitxer s'executa primer la comprovació de sintaxi. Si hi ha errors, el fitxer
només s'escriu després de confirmar amb *Desa-ho igualment*; els diagnòstics es mostren al
tauler **Diagnòstics** i se subratllen a l'editor.

## Proves

```bash
.venv/bin/python -m pytest
```

Les proves cobreixen l'analitzador/validador PDDL, la comprovació creuada
domini/problema, l'analitzador de sortida de FF i els catàlegs de traducció; no
necessiten una pantalla Qt.

## Localització

La interfície està disponible en anglès (per defecte), espanyol i català. Trieu un idioma
a **Visualitza → Idioma** (o deixeu *Per defecte del sistema*); el canvi s'aplica en
reiniciar l'aplicació. Qualsevol configuració regional `es_*` usa el catàleg espanyol i
qualsevol `ca_*` el català.

Les traduccions usen catàlegs gettext a `src/pddl_gui/locale/` (es carreguen les
traduccions `qtbase_es` / `qtbase_ca` de Qt per als diàlegs estàndard). Després d'afegir o
canviar cadenes traduïdes:

```bash
pybabel extract -F babel.cfg -o src/pddl_gui/locale/pddl_gui.pot src/
pybabel update -i src/pddl_gui/locale/pddl_gui.pot -d src/pddl_gui/locale
# editeu src/pddl_gui/locale/{es,ca}/LC_MESSAGES/pddl_gui.po
pybabel compile -D pddl_gui -d src/pddl_gui/locale
```

Els fitxers `.mo` compilats es generen, no es versionen, i s'inclouen al wheel mitjançant
`[tool.setuptools.package-data]`.

## Versionat

La versió resideix a `pyproject.toml` i `src/pddl_gui/__init__.py` i es gestiona amb
[bumpver](https://github.com/mgangste7/bumpver):

```bash
.venv/bin/bumpver show
.venv/bin/bumpver update --patch --dry   # previsualitzar el canvi
.venv/bin/bumpver update --patch         # 0.1.0 -> 0.1.1
.venv/bin/bumpver update --minor         # 0.1.1 -> 0.2.0
.venv/bin/bumpver update --major         # 0.2.0 -> 1.0.0
.venv/bin/bumpver update --set-version 1.0.0
```

`bumpver update` reescriu cada ubicació de versió indicada a
`[tool.bumpver.file_patterns]`. Perquè bumpver faci el commit, l'etiqueta i la pujada
automàticament, establiu `commit = true`, `tag = true` i, opcionalment, `push = true` a
`[tool.bumpver]`.

## Compilació i publicació a PyPI

```bash
pybabel compile -D pddl_gui -d src/pddl_gui/locale   # incloure les traduccions
uv build                          # wheel + sdist a dist/
.venv/bin/twine check dist/*
.venv/bin/twine upload dist/*      # o: uv publish
```

Les credencials poden provenir d'un testimoni d'API de PyPI
(`TWINE_USERNAME=__token__`, `TWINE_PASSWORD=pypi-...`) o de `~/.pypirc`. El flux de
treball de GitHub Actions a `.github/workflows/publish.yml` publica a les etiquetes `v*`
mitjançant la publicació de confiança de PyPI.

## Estructura del projecte

```
src/pddl_gui/
├─ app.py                 punt d'entrada, configuració d'idioma/traductors
├─ main_window.py         menús, pestanyes, taulers, flux desa/valida/executa
├─ editor.py              PddlEditor (giny QScintilla)
├─ find_replace_dialog.py diàleg de cerca i substitució
├─ lexer.py               ressaltat de sintaxi PDDL
├─ i18n.py                utilitats de gettext i resolució d'idioma
├─ planner.py             executor de FF / Metric-FF basat en QProcess
├─ output_panel.py        sortida sense format/amb format + desa
├─ settings.py            QSettings (camins dels planificadors, planificador actiu, idioma, estat de la finestra, sessió, temps d'espera)
├─ theme.py               temes de color clar/fosc
├─ locale/                catàlegs gettext (pddl_gui.pot, es/, ca/)
└─ pddl/                  tokenitzador, analitzador, validador, vocabulari d'autocompletat i analitzador de sortida de FF sense Qt
babel.cfg                 configuració d'extracció de gettext
resources/examples/       domini i problema d'exemple (gripper)
tests/                    suite de pytest
```

## Llicència

Aquest projecte es distribueix sota la Llicència Pública General de GNU v3.0 o posterior
(GPL-3.0-or-later), d'acord amb la dependència PyQt6, llicenciada sota GPL. Vegeu
[LICENSE](LICENSE). Si teniu una llicència comercial de Qt, podeu relicenciar el projecte
en conseqüència.
