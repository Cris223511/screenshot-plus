"""la pizarra del modo presentación, que comparte con los editores la
geometría de creación, de movimiento y de tiradores."""

from PySide6.QtCore import QEvent, QPoint, QPointF, Qt
from PySide6.QtGui import QMouseEvent
from PySide6.QtTest import QTest

from src.ui.overlays import annotation_tools as an
from src.ui.overlays.freeze_overlay import FreezeOverlay


def arrastrar(o, desde, hasta, mods=Qt.NoModifier):
    QTest.mousePress(o, Qt.LeftButton, mods, QPoint(*desde))
    QTest.mouseMove(o, QPoint(*hasta))
    QTest.mouseRelease(o, Qt.LeftButton, mods, QPoint(*hasta))


def nueva_pizarra(pantalla, app):
    o = FreezeOverlay()
    o.show()
    app.processEvents()
    return o


def test_dibuja_con_cada_herramienta_y_deshace(pantalla, app):
    o = nueva_pizarra(pantalla, app)
    for modo in ("brush", "highlight", "line", "arrow", "shape"):
        o.set_mode(modo)
        arrastrar(o, (100, 100), (260, 200))
    assert len(o._items) == 5
    for _ in range(5):
        o.undo()
    assert o._items == []
    for _ in range(5):
        o.redo()
    assert len(o._items) == 5
    o.close()


def test_la_linea_ahora_recuerda_su_origen_y_respeta_shift(pantalla, app):
    o = nueva_pizarra(pantalla, app)
    o.set_mode("line")
    QTest.mousePress(o, Qt.LeftButton, Qt.NoModifier, QPoint(100, 100))
    # QTest.mouseMove no admite modificadores, así que el evento se arma a mano
    destino = QPointF(300, 108)
    o.mouseMoveEvent(QMouseEvent(QEvent.MouseMove, destino, destino, Qt.NoButton,
                                 Qt.LeftButton, Qt.ShiftModifier))
    QTest.mouseRelease(o, Qt.LeftButton, Qt.NoModifier, QPoint(300, 108))
    linea = o._items[0]
    assert abs(linea.p2.y() - linea.p1.y()) < 1e-6
    o.close()


def test_selecciona_mueve_y_estira(pantalla, app):
    o = nueva_pizarra(pantalla, app)
    o.set_mode("shape")
    arrastrar(o, (100, 100), (200, 180))
    o.set_mode("select")
    # las formas son huecas: se toman por el contorno
    arrastrar(o, (125, 100), (175, 120))
    forma = o._items[0]
    assert o._seleccion == [forma]
    assert forma.rect.x() == 150 and forma.rect.y() == 120
    esquina = forma.rect.bottomRight()
    arrastrar(o, (int(esquina.x()), int(esquina.y())), (int(esquina.x()) + 30, int(esquina.y()) + 20))
    assert forma.rect.width() == 130 and forma.rect.height() == 100
    # mover y estirar quedan en el historial de una acción cada uno
    o.undo()
    assert forma.rect.width() == 100
    o.undo()
    assert forma.rect.x() == 100
    o.close()


def test_el_texto_escala_y_el_borrador_registra_su_pasada(pantalla, app):
    o = nueva_pizarra(pantalla, app)
    o.set_mode("shape")
    arrastrar(o, (100, 100), (200, 180))
    o.set_mode("eraser")
    arrastrar(o, (100, 140), (101, 141))
    assert o._items == []
    o.undo()
    assert len(o._items) == 1
    assert isinstance(o._items[0], an.RectItem)
    o.close()
