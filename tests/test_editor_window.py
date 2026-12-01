"""comportamiento del editor de ventana de la captura con desplazamiento."""

from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QColor, QImage
from PySide6.QtTest import QTest

from src.ui.editor_window import EditorWindow
from src.ui.overlays import annotation_tools as an


def nueva_ventana(app):
    imagen = QImage(600, 1200, QImage.Format_RGB32)
    imagen.fill(QColor("#ffffff"))
    v = EditorWindow(imagen)
    v.show()
    app.processEvents()
    return v


def arrastrar(canvas, desde, hasta):
    QTest.mousePress(canvas, Qt.LeftButton, Qt.NoModifier, QPoint(*desde))
    QTest.mouseMove(canvas, QPoint(*hasta))
    QTest.mouseRelease(canvas, Qt.LeftButton, Qt.NoModifier, QPoint(*hasta))


def test_arranca_en_formas_y_conserva_la_herramienta_al_dibujar(app):
    v = nueva_ventana(app)
    c = v._canvas
    z = c.zoom
    assert c.tool == "shape"
    arrastrar(c, (int(100 * z), int(100 * z)), (int(300 * z), int(220 * z)))
    assert len(c.items) == 1
    assert c.seleccion == []
    assert c.tool == "shape"
    v.close()


def test_el_pincel_y_las_lineas_se_comportan_como_en_el_editor_de_region(app):
    v = nueva_ventana(app)
    c = v._canvas
    z = c.zoom
    v._barra._botones["arrow"].click()
    arrastrar(c, (int(100 * z), int(100 * z)), (int(300 * z), int(220 * z)))
    assert c.tool == "select"
    assert len(c.seleccion) == 1
    v._barra._botones["brush"].click()
    arrastrar(c, (int(50 * z), int(50 * z)), (int(90 * z), int(70 * z)))
    assert c.tool == "brush"
    v.close()


def test_edita_en_vivo_lo_seleccionado(app):
    v = nueva_ventana(app)
    c = v._canvas
    z = c.zoom
    v._barra._botones["line"].click()
    arrastrar(c, (int(100 * z), int(100 * z)), (int(300 * z), int(220 * z)))
    linea = c.seleccion[0]
    c.aplicar_color(QColor("#00aa00"))
    c.aplicar_grosor(9)
    assert linea.color == QColor("#00aa00") and linea.width == 9
    v.close()


def test_recorte_y_exportacion(app):
    v = nueva_ventana(app)
    c = v._canvas
    v._btn_recorte.setChecked(True)
    c.crop_rect = an.QRectF(100, 200, 300, 400)
    v._btn_recorte.setChecked(False)
    salida = c.exportar()
    assert (salida.width(), salida.height()) == (300, 400)
    v.close()


def test_zoom_y_texto_en_linea(app):
    v = nueva_ventana(app)
    c = v._canvas
    c.set_zoom(1.0)
    v._barra._botones["text"].click()
    QTest.mouseClick(c, Qt.LeftButton, Qt.NoModifier, QPoint(80, 90))
    assert c.editando_texto
    c._editor.setText("nota")
    c.finalizar_texto()
    assert isinstance(c.items[0], an.TextItem)
    assert c.items[0].pos.x() == 80
    v.close()
