"""genera las imágenes de assets/screenshots que usa el README.

la interfaz se dibuja con la plataforma "offscreen" de Qt, así que no hace
falta ninguna pantalla ni se toca la sesión de escritorio real. como fondo
de la captura se usa una pantalla ficticia dibujada por este mismo script,
para que ninguna imagen del repositorio muestre contenido personal.

uso, desde la raíz del proyecto:
    python scripts/generar_capturas.py
"""

import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
# la plataforma offscreen no trae tipografías propias, se usan las de windows
os.environ.setdefault("QT_QPA_FONTDIR", os.path.join(os.environ.get("WINDIR", "C:/Windows"), "Fonts"))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# pynput entra antes que PySide6, igual que en main.py
import pynput  # noqa: F401, E402

from PySide6.QtCore import QPoint, QPointF, QRectF, Qt  # noqa: E402
from PySide6.QtGui import QColor, QFont, QImage, QPainter, QPen  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

DESTINO = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "screenshots")
ANCHO, ALTO = 1280, 860


def pantalla_ficticia() -> QImage:
    """un escritorio inventado con un panel de ventas, para fotografiar."""
    imagen = QImage(ANCHO, ALTO, QImage.Format_RGB32)
    imagen.fill(QColor("#eef1f6"))
    p = QPainter(imagen)
    p.setRenderHint(QPainter.Antialiasing)
    # barra lateral
    p.fillRect(0, 0, 220, ALTO, QColor("#1f2733"))
    p.setPen(QColor("#e9edf5"))
    p.setFont(QFont("Segoe UI", 15, QFont.Bold))
    p.drawText(QRectF(28, 24, 180, 36), Qt.AlignVCenter, "Panel Norte")
    p.setFont(QFont("Segoe UI", 11))
    for i, texto in enumerate(("Resumen", "Ventas", "Clientes", "Inventario", "Informes", "Ajustes")):
        if i == 1:
            p.setBrush(QColor("#2f7df6"))
            p.setPen(Qt.NoPen)
            p.drawRoundedRect(QRectF(14, 96 + i * 46, 192, 38), 8, 8)
        p.setPen(QColor("#e9edf5") if i == 1 else QColor("#9aa6ba"))
        p.drawText(QRectF(34, 96 + i * 46, 160, 38), Qt.AlignVCenter, texto)
    # encabezado
    p.setPen(QColor("#1b2230"))
    p.setFont(QFont("Segoe UI", 20, QFont.Bold))
    p.drawText(QRectF(260, 28, 600, 44), Qt.AlignVCenter, "Ventas del trimestre")
    # tarjetas de cifras
    cifras = (("Ingresos", "S/ 128 450", "#2f7df6"), ("Pedidos", "1 284", "#16a37f"), ("Ticket medio", "S/ 99,80", "#e08a1e"))
    for i, (titulo, valor, color) in enumerate(cifras):
        x = 260 + i * 330
        p.setPen(QPen(QColor("#d9dfea"), 1))
        p.setBrush(QColor("#ffffff"))
        p.drawRoundedRect(QRectF(x, 100, 300, 120), 12, 12)
        p.setPen(QColor("#6b7689"))
        p.setFont(QFont("Segoe UI", 11))
        p.drawText(QRectF(x + 22, 116, 250, 28), Qt.AlignVCenter, titulo)
        p.setPen(QColor(color))
        p.setFont(QFont("Segoe UI", 24, QFont.Bold))
        p.drawText(QRectF(x + 22, 150, 260, 52), Qt.AlignVCenter, valor)
    # gráfico de barras
    p.setPen(QPen(QColor("#d9dfea"), 1))
    p.setBrush(QColor("#ffffff"))
    p.drawRoundedRect(QRectF(260, 250, 620, 440), 12, 12)
    p.setPen(QColor("#1b2230"))
    p.setFont(QFont("Segoe UI", 13, QFont.Bold))
    p.drawText(QRectF(284, 262, 400, 34), Qt.AlignVCenter, "Ingresos por mes")
    alturas = (150, 210, 180, 260, 230, 320)
    meses = ("Ene", "Feb", "Mar", "Abr", "May", "Jun")
    p.setFont(QFont("Segoe UI", 10))
    for i, h in enumerate(alturas):
        x = 300 + i * 92
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#2f7df6") if i == 5 else QColor("#b8cdf5"))
        p.drawRoundedRect(QRectF(x, 650 - h, 52, h), 6, 6)
        p.setPen(QColor("#6b7689"))
        p.drawText(QRectF(x - 10, 656, 72, 22), Qt.AlignCenter, meses[i])
    # tabla de clientes
    p.setPen(QPen(QColor("#d9dfea"), 1))
    p.setBrush(QColor("#ffffff"))
    p.drawRoundedRect(QRectF(910, 250, 330, 440), 12, 12)
    p.setPen(QColor("#1b2230"))
    p.setFont(QFont("Segoe UI", 13, QFont.Bold))
    p.drawText(QRectF(932, 262, 280, 34), Qt.AlignVCenter, "Clientes recientes")
    p.setFont(QFont("Segoe UI", 11))
    filas = (("Ana Quispe", "ana@correo-ejemplo.com"), ("Luis Paredes", "luis@correo-ejemplo.com"),
             ("Marta Rojas", "marta@correo-ejemplo.com"), ("Jorge Salas", "jorge@correo-ejemplo.com"),
             ("Rosa Medina", "rosa@correo-ejemplo.com"))
    for i, (nombre, correo) in enumerate(filas):
        y = 310 + i * 66
        p.setPen(QColor("#1b2230"))
        p.drawText(QRectF(932, y, 280, 26), Qt.AlignVCenter, nombre)
        p.setPen(QColor("#6b7689"))
        p.setFont(QFont("Segoe UI", 10))
        p.drawText(QRectF(932, y + 24, 280, 24), Qt.AlignVCenter, correo)
        p.setFont(QFont("Segoe UI", 11))
    p.end()
    return imagen


def guardar(widget, nombre: str):
    os.makedirs(DESTINO, exist_ok=True)
    ruta = os.path.join(DESTINO, nombre)
    widget.grab().save(ruta)
    print("guardada", ruta)


def arrastrar(o, desde, hasta):
    QTest.mousePress(o, Qt.LeftButton, Qt.NoModifier, QPoint(*desde))
    QTest.mouseMove(o, QPoint(*hasta))
    QTest.mouseRelease(o, Qt.LeftButton, Qt.NoModifier, QPoint(*hasta))


def captura_editor(app):
    """el editor de región con una selección anotada y la barra a la vista."""
    from src.ui.overlays.selection_overlay import SelectionOverlay
    o = SelectionOverlay()
    o.setGeometry(0, 0, ANCHO, ALTO)
    o.show()
    app.processEvents()
    arrastrar(o, (250, 80), (1250, 640))
    app.processEvents()

    # un rectángulo y una flecha sobre la cifra de ingresos
    o.aplicar_grosor(4)
    arrastrar(o, (278, 112), (578, 238))
    o._barra._botones["arrow"].click()
    arrastrar(o, (420, 360), (420, 246))
    # un texto con la indicación
    o._barra._botones["text"].click()
    QTest.mouseClick(o, Qt.LeftButton, Qt.NoModifier, QPoint(300, 368))
    o._editor.setText("Ingresos del trimestre")
    o.finalizar_texto()
    # los correos de los clientes quedan ocultos con el pincel de ocultar
    o._barra._botones["pixelate"].click()
    o.aplicar_pixel("size", 26)
    o.aplicar_pixel("amount", 7)
    for y in (348, 413, 479, 545, 611):
        arrastrar(o, (934, y), (1110, y))
    # al final se vuelve a las formas, que es como queda la herramienta
    o._barra._botones["shape"].click()
    o.seleccion = []
    # la barra aparece con un fundido corto; se espera a que termine
    QTest.qWait(500)
    guardar(o, "editor.png")
    o.close()


def captura_pizarra(app):
    """la pizarra de presentación con trazos y el panel lateral."""
    from src.ui.overlays.floating_toolbar import FloatingToolbar
    from src.ui.overlays.freeze_overlay import FreezeOverlay
    o = FreezeOverlay()
    # sin el aviso de bienvenida que aparece la primera vez
    o._aviso_inicial_dado = True
    o.setGeometry(0, 0, ANCHO, ALTO)
    o.show()
    app.processEvents()
    o.set_mode("shape")
    o.ancho = 5.0
    arrastrar(o, (258, 248), (884, 692))
    o.set_mode("arrow")
    arrastrar(o, (1000, 150), (850, 330))
    o.set_mode("brush")
    o.color = QColor("#16a37f")
    arrastrar(o, (262, 82), (520, 80))
    o.set_mode("zoom")
    app.processEvents()

    barra = FloatingToolbar()
    barra.show()
    barra.set_checked_silent("shape")
    QTest.qWait(600)

    base = o.grab().toImage()
    p = QPainter(base)
    panel = barra.grab().toImage()
    p.drawImage(QPointF(ANCHO - panel.width() - 24, 24), panel)
    p.end()
    os.makedirs(DESTINO, exist_ok=True)
    ruta = os.path.join(DESTINO, "pizarra.png")
    base.save(ruta)
    print("guardada", ruta)
    barra.close()
    o.close()


def captura_panel(app):
    from src.ui.main_window import MainWindow
    ventana = MainWindow()
    ventana.show()
    QTest.qWait(300)
    guardar(ventana, "panel.png")
    ventana.close()


def captura_opciones(app):
    from src.ui.dialogs.settings_dialog import SettingsDialog
    dialogo = SettingsDialog()
    dialogo.show()
    QTest.qWait(300)
    guardar(dialogo, "opciones.png")
    dialogo.close()


def main():
    app = QApplication.instance() or QApplication([])
    from src.core import capture
    from src.ui.themes.theme_manager import theme
    # las imágenes se toman siempre con el tema claro, sin tocar las preferencias
    theme._tema = "light"
    theme.apply()
    fondo = pantalla_ficticia()
    capture.grab_virtual_screen = lambda: fondo
    capture.device_pixel_ratio = lambda: 1.0
    capture.force_foreground = lambda hwnd: None

    captura_editor(app)
    captura_pizarra(app)
    captura_panel(app)
    captura_opciones(app)


if __name__ == "__main__":
    main()
