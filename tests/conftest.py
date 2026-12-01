"""preparación común de las pruebas.

las pruebas de la interfaz corren con la plataforma "offscreen" de Qt, así
no abren ventanas reales ni necesitan una pantalla. la captura de pantalla
se reemplaza por una imagen fija para que el resultado sea predecible.
"""

import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# pynput se importa antes que PySide6 por el conflicto entre shiboken y six,
# el mismo orden que respeta main.py
import pynput  # noqa: F401, E402

import pytest  # noqa: E402
from PySide6.QtGui import QColor, QImage  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

ANCHO, ALTO = 800, 600


@pytest.fixture(scope="session")
def app():
    aplicacion = QApplication.instance() or QApplication([])
    from src.ui.themes.theme_manager import theme
    theme.apply()
    return aplicacion


@pytest.fixture
def pantalla(app, monkeypatch):
    """una "captura de pantalla" azul de 800 x 600 sin escalado."""
    from src.core import capture
    imagen = QImage(ANCHO, ALTO, QImage.Format_RGB32)
    imagen.fill(QColor("#336699"))
    monkeypatch.setattr(capture, "grab_virtual_screen", lambda: imagen)
    monkeypatch.setattr(capture, "device_pixel_ratio", lambda: 1.0)
    monkeypatch.setattr(capture, "force_foreground", lambda hwnd: None)
    return imagen
