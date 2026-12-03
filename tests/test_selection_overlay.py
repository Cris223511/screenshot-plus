"""comportamiento del editor de la captura de región."""

from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtTest import QTest

from src.ui.overlays import annotation_tools as an
from src.ui.overlays.selection_overlay import SelectionOverlay


def arrastrar(o, desde, hasta, mods=Qt.NoModifier):
    QTest.mousePress(o, Qt.LeftButton, mods, QPoint(*desde))
    QTest.mouseMove(o, QPoint(*hasta))
    QTest.mouseRelease(o, Qt.LeftButton, mods, QPoint(*hasta))


def nuevo_overlay(pantalla, app):
    o = SelectionOverlay()
    o.show()
    app.processEvents()
    arrastrar(o, (100, 100), (500, 400))
    app.processEvents()
    return o


def test_selecciona_la_zona_y_queda_en_formas(pantalla, app):
    o = nuevo_overlay(pantalla, app)
    assert o._fase == "editando"
    assert (o._sel.x(), o._sel.y(), o._sel.width(), o._sel.height()) == (100, 100, 400, 300)
    # al terminar la selección la herramienta es la de formas y la barrita
    # con todas las figuras no se abre sola
    assert o.tool == "shape"
    assert o._barra.herramienta == "shape"
    assert not o._barra.selector_visible()
    # y las opciones (color, grosor...) sí están a la vista
    assert o._barra.hay_opciones
    o.close()


def test_dibuja_una_forma_y_sigue_en_formas(pantalla, app):
    o = nuevo_overlay(pantalla, app)
    arrastrar(o, (150, 150), (250, 220))
    assert len(o.items) == 1
    assert isinstance(o.items[0], an.RectItem)
    # la forma recién dibujada no queda tomada y la herramienta no cambia
    assert o.seleccion == []
    assert o.tool == "shape"
    arrastrar(o, (300, 150), (380, 250))
    assert len(o.items) == 2
    o.close()


def test_la_barrita_de_figuras_se_abre_con_el_segundo_clic(pantalla, app):
    o = nuevo_overlay(pantalla, app)
    boton = o._barra._botones["shape"]
    boton.click()
    assert o._barra.selector_visible()
    boton.click()
    assert not o._barra.selector_visible()
    boton.click()
    assert o._barra.selector_visible()
    # elegir una figura la deja activa y cierra la barrita
    o._barra.panel_figuras.findChildren(type(boton))[2].click()
    assert o.forma == "ellipse"
    assert not o._barra.selector_visible()
    arrastrar(o, (150, 150), (250, 220))
    assert isinstance(o.items[0], an.EllipseItem)
    o.close()


def test_volver_a_formas_desde_otra_herramienta_no_abre_la_barrita(pantalla, app):
    o = nuevo_overlay(pantalla, app)
    o._barra._botones["brush"].click()
    assert o.tool == "brush"
    o._barra._botones["shape"].click()
    assert o.tool == "shape"
    assert not o._barra.selector_visible()
    o.close()


def test_las_lineas_siguen_quedando_seleccionadas(pantalla, app):
    o = nuevo_overlay(pantalla, app)
    o._barra._botones["line"].click()
    arrastrar(o, (150, 150), (300, 250))
    assert len(o.seleccion) == 1
    assert o.tool == "select"
    o.close()


def test_mueve_y_estira_una_forma_con_la_seleccion(pantalla, app):
    o = nuevo_overlay(pantalla, app)
    arrastrar(o, (150, 150), (250, 220))
    o._barra._botones["select"].click()
    # las formas son huecas: se toman por su contorno, no por el interior
    arrastrar(o, (150, 185), (210, 205))
    forma = o.items[0]
    assert o.seleccion == [forma]
    assert forma.rect.x() == 210 and forma.rect.y() == 170
    # el tirador inferior derecha estira la forma
    esquina = forma.rect.bottomRight()
    arrastrar(o, (int(esquina.x()), int(esquina.y())), (int(esquina.x()) + 40, int(esquina.y()) + 30))
    assert forma.rect.width() == 140 and forma.rect.height() == 100
    o.close()


def test_deshacer_rehacer_y_limpiar(pantalla, app):
    o = nuevo_overlay(pantalla, app)
    arrastrar(o, (150, 150), (250, 220))
    arrastrar(o, (300, 150), (380, 250))
    o.deshacer()
    assert len(o.items) == 1
    o.rehacer()
    assert len(o.items) == 2
    o.limpiar()
    assert o.items == []
    o.close()


def test_lupa_y_lineas_guia_al_cambiar_el_tamano_de_la_seleccion(pantalla, app):
    o = nuevo_overlay(pantalla, app)
    o._barra._botones["select"].click()
    assert o._cursor is None and o._guia is None

    # tirador del borde derecho: solo línea vertical
    QTest.mousePress(o, Qt.LeftButton, Qt.NoModifier, QPoint(500, 250))
    assert o._arrastre["modo"] == "sel_tirador"
    QTest.mouseMove(o, QPoint(560, 250))
    assert o._cursor is not None
    assert o._guia == (560, None)
    QTest.mouseRelease(o, Qt.LeftButton, Qt.NoModifier, QPoint(560, 250))
    assert o._cursor is None and o._guia is None
    assert o._sel.right() == 560

    # tirador del borde superior: solo línea horizontal
    QTest.mousePress(o, Qt.LeftButton, Qt.NoModifier, QPoint(330, 100))
    QTest.mouseMove(o, QPoint(330, 70))
    assert o._guia == (None, 70)
    QTest.mouseRelease(o, Qt.LeftButton, Qt.NoModifier, QPoint(330, 70))

    # esquina: las dos líneas
    QTest.mousePress(o, Qt.LeftButton, Qt.NoModifier, QPoint(560, 400))
    QTest.mouseMove(o, QPoint(590, 430))
    assert o._guia == (590, 430)
    QTest.mouseRelease(o, Qt.LeftButton, Qt.NoModifier, QPoint(590, 430))
    assert o._guia is None
    o.close()


def test_la_cruz_aparece_al_trazar_la_zona_inicial(pantalla, app):
    o = SelectionOverlay()
    o.show()
    app.processEvents()
    QTest.mouseMove(o, QPoint(100, 100))
    assert o._guia is None
    QTest.mousePress(o, Qt.LeftButton, Qt.NoModifier, QPoint(100, 100))
    QTest.mouseMove(o, QPoint(300, 220))
    assert o._guia == (300, 220)
    QTest.mouseRelease(o, Qt.LeftButton, Qt.NoModifier, QPoint(300, 220))
    assert o._guia is None
    o.close()


def test_lupa_y_guias_se_pintan_sin_errores(pantalla, app):
    o = nuevo_overlay(pantalla, app)
    o._barra._botones["select"].click()
    QTest.mousePress(o, Qt.LeftButton, Qt.NoModifier, QPoint(500, 400))
    QTest.mouseMove(o, QPoint(540, 430))
    imagen = o.grab().toImage()
    assert not imagen.isNull()
    QTest.mouseRelease(o, Qt.LeftButton, Qt.NoModifier, QPoint(540, 430))
    o.close()


def test_la_lupa_no_se_esconde_detras_de_la_barra(pantalla, app):
    o = nuevo_overlay(pantalla, app)
    o._barra._botones["select"].click()
    cursor = QPointF(o._sel.right(), o._sel.bottom())
    marco = o._marco_lupa(cursor)
    for ocupado in o._barra.geometrias_visibles():
        assert not marco.intersects(ocupado.toRectF())
    o.close()


def test_texto_seleccion_y_borrado(pantalla, app):
    o = nuevo_overlay(pantalla, app)
    o._barra._botones["text"].click()
    QTest.mouseClick(o, Qt.LeftButton, Qt.NoModifier, QPoint(200, 200))
    assert o.editando_texto
    o._editor.setText("hola")
    o.finalizar_texto()
    assert isinstance(o.items[0], an.TextItem)
    assert o.seleccion == [o.items[0]]
    assert o.tool == "select"
    o.borrar_seleccion()
    assert o.items == []
    o.close()


def test_exporta_el_recorte_con_las_anotaciones(pantalla, app):
    o = nuevo_overlay(pantalla, app)
    arrastrar(o, (150, 150), (250, 220))
    salida = o._exportar()
    assert (salida.width(), salida.height()) == (400, 300)
    o.close()
