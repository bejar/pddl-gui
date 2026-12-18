"""Application entry point."""

from __future__ import annotations

import sys

from PyQt6.QtCore import QLibraryInfo, QLocale, QTranslator
from PyQt6.QtWidgets import QApplication

from .i18n import install_language, resolve_language
from .main_window import MainWindow
from .settings import Settings


def install_qt_translations(app: QApplication, language: str) -> list[QTranslator]:
    """Load Qt's own translations (standard dialogs, buttons) for *language*."""
    translators: list[QTranslator] = []
    if language == "en":
        return translators
    translations_path = QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)
    for catalog in (f"qtbase_{language}", f"qt_{language}"):
        translator = QTranslator(app)
        if translator.load(catalog, translations_path):
            app.installTranslator(translator)
            translators.append(translator)
    return translators


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("PDDL GUI")
    app.setOrganizationName("pddl-gui")

    settings = Settings()
    language = resolve_language(settings.language, QLocale.system().name())
    install_language(language)
    QLocale.setDefault(QLocale(language))
    # Keep the translators alive for the lifetime of the application.
    app._qt_translators = install_qt_translations(app, language)  # type: ignore[attr-defined]

    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
