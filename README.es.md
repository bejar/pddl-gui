# PDDL GUI

Una interfaz gráfica de escritorio para editar archivos de dominio y problema PDDL y
ejecutarlos con [FF (Fast Forward)](https://fai.cs.uni-saarland.de/hoffmann/ff.html) o
Metric-FF.

Disponible en: [English](README.md) · [Español](README.es.md) · [Català](README.ca.md)

## Características

- Editor PDDL con pestañas basado en QScintilla y resaltado de sintaxis PDDL
- Resaltado de paréntesis coincidentes, cierre automático de `(` e indicador de
  equilibrio de paréntesis
- Autocompletado de palabras clave PDDL
  (`Ctrl+Espacio`, se activa o desactiva en Ver → Autocompletado)
- Resaltado con fondo tintado por sección para predicados, funciones, acciones,
  objetos, init y metric
- Buscar y reemplazar en el editor (`Ctrl+F` / `Ctrl+H`, con expresiones regulares,
  palabras completas, distinción de mayúsculas y búsqueda circular)
- Comprobación de sintaxis al guardar: estructura, secciones, acciones, expresiones y
  verificaciones cruzadas entre dominio y problema (nombre del dominio, predicados no
  declarados, discrepancias de aridad)
- Ejecuta FF o Metric-FF de forma asíncrona (`ff -o domain.pddl -f problem.pddl`) en un
  directorio temporal y captura la salida
- Panel de salida del planificador con vistas sin formato y con formato (tabla de pasos
  del plan, longitud, tiempo, coste)
- Entradas de menú para configurar la ruta de cada planificador, cambiar entre ellos y
  guardar la salida del planificador (Markdown, texto o JSON)
- Interfaz en inglés, español y catalán (Ver → Idioma)
- Temas claro y oscuro (Ver → Tema), recordados entre sesiones
- Recuerda la geometría de la ventana y el último directorio usado entre sesiones
- Restaura las pestañas abiertas de la sesión anterior

## Requisitos

- Python 3.10+
- PyQt6 y PyQt6-QScintilla
- Un ejecutable `ff` (configure su ruta en la aplicación)

## Instalación y ejecución

```bash
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -e ".[dev]"
.venv/bin/pddl-gui
```

o ejecútelo como módulo:

```bash
PYTHONPATH=src .venv/bin/python -m pddl_gui
```

## Uso

1. Abra `resources/examples/gripper/domain.pddl` y `problem.pddl` (Archivo → Abrir…).
2. Configure las rutas de los planificadores con **Planificador → Configurar la ruta del
   planificador FF…** y **Planificador → Configurar la ruta del planificador Metric-FF…**
   (por ejemplo `/home/user/.local/bin/ff`).
3. Elija el planificador con **Planificador → Usar planificador → FF** o **Metric-FF**
   (el activo se muestra en la barra de estado).
4. Pulse **Planificador → Ejecutar el planificador** (`Ctrl+R`).
5. Revise la salida en el panel **Salida del planificador** y guárdela con
   **Planificador → Guardar la salida del planificador…** (`Ctrl+E`).

Al guardar un archivo se ejecuta primero la comprobación de sintaxis. Si hay errores, el
archivo solo se escribe tras confirmar con *Guardar de todos modos*; los diagnósticos se
muestran en el panel **Diagnósticos** y se subrayan en el editor.

## Pruebas

```bash
.venv/bin/python -m pytest
```

Las pruebas cubren el analizador/validador PDDL, la verificación cruzada
dominio/problema, el analizador de salida de FF y los catálogos de traducción; no
necesitan una pantalla Qt.

## Localización

La interfaz está disponible en inglés (predeterminado), español y catalán. Elija un
idioma en **Ver → Idioma** (o deje *Predeterminado del sistema*); el cambio se aplica al
reiniciar la aplicación. Cualquier configuración regional `es_*` usa el catálogo español
y cualquier `ca_*` el catalán.

Las traducciones usan catálogos gettext en `src/pddl_gui/locale/` (se cargan las
traducciones `qtbase_es` / `qtbase_ca` de Qt para los diálogos estándar). Tras añadir o
cambiar cadenas traducidas:

```bash
pybabel extract -F babel.cfg -o src/pddl_gui/locale/pddl_gui.pot src/
pybabel update -i src/pddl_gui/locale/pddl_gui.pot -d src/pddl_gui/locale
# edite src/pddl_gui/locale/{es,ca}/LC_MESSAGES/pddl_gui.po
pybabel compile -D pddl_gui -d src/pddl_gui/locale
```

Los archivos `.mo` compilados se generan, no se versionan, y se incluyen en el wheel
mediante `[tool.setuptools.package-data]`.

## Versionado

La versión reside en `pyproject.toml` y `src/pddl_gui/__init__.py` y se gestiona con
[bumpver](https://github.com/mgangste7/bumpver):

```bash
.venv/bin/bumpver show
.venv/bin/bumpver update --patch --dry   # previsualizar el cambio
.venv/bin/bumpver update --patch         # 0.1.0 -> 0.1.1
.venv/bin/bumpver update --minor         # 0.1.1 -> 0.2.0
.venv/bin/bumpver update --major         # 0.2.0 -> 1.0.0
.venv/bin/bumpver update --set-version 1.0.0
```

`bumpver update` reescribe cada ubicación de versión indicada en
`[tool.bumpver.file_patterns]`. Para que bumpver haga el commit, la etiqueta y la subida
automáticamente, establezca `commit = true`, `tag = true` y, opcionalmente,
`push = true` en `[tool.bumpver]`.

## Compilación y publicación en PyPI

```bash
pybabel compile -D pddl_gui -d src/pddl_gui/locale   # incluir las traducciones
uv build                          # wheel + sdist en dist/
.venv/bin/twine check dist/*
.venv/bin/twine upload dist/*      # o: uv publish
```

Las credenciales pueden proceder de un token de API de PyPI
(`TWINE_USERNAME=__token__`, `TWINE_PASSWORD=pypi-...`) o de `~/.pypirc`. El flujo de
trabajo de GitHub Actions en `.github/workflows/publish.yml` publica en las etiquetas
`v*` mediante la publicación de confianza de PyPI.

## Estructura del proyecto

```
src/pddl_gui/
├─ app.py                 punto de entrada, configuración de idioma/traductores
├─ main_window.py         menús, pestañas, paneles, flujo guardar/validar/ejecutar
├─ editor.py              PddlEditor (widget QScintilla)
├─ find_replace_dialog.py diálogo de buscar y reemplazar
├─ lexer.py               resaltado de sintaxis PDDL
├─ i18n.py                utilidades de gettext y resolución de idioma
├─ planner.py             ejecutor de FF / Metric-FF basado en QProcess
├─ output_panel.py        salida sin formato/con formato + guardado
├─ settings.py            QSettings (rutas de planificadores, planificador activo, idioma, estado de la ventana, sesión, tiempo de espera)
├─ theme.py               temas de color claro/oscuro
├─ locale/                catálogos gettext (pddl_gui.pot, es/, ca/)
└─ pddl/                  tokenizador, analizador, validador, vocabulario de autocompletado y analizador de salida de FF sin Qt
babel.cfg                 configuración de extracción de gettext
resources/examples/       dominio y problema de ejemplo (gripper)
tests/                    suite de pytest
```

## Licencia

Este proyecto se distribuye bajo la Licencia Pública General de GNU v3.0 o posterior
(GPL-3.0-or-later), en consonancia con la dependencia PyQt6, licenciada bajo GPL.
Consulte [LICENSE](LICENSE). Si dispone de una licencia comercial de Qt, puede volver a
licenciar el proyecto en consecuencia.
