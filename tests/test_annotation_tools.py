"""geometría y reglas del modelo de anotaciones."""

from PySide6.QtCore import QPointF, QRectF
from PySide6.QtGui import QColor, QFont, QImage

from src.ui.overlays import annotation_tools as an


def test_los_ocho_tiradores_de_un_rectangulo():
    puntos = an.tiradores_rect(QRectF(0, 0, 100, 60))
    assert len(puntos) == 8
    assert puntos[0] == QPointF(0, 0)
    assert puntos[4] == QPointF(100, 60)
    assert puntos[1] == QPointF(50, 0)


def test_cada_tirador_mueve_su_borde():
    base = QRectF(10, 10, 100, 100)
    assert an.mover_tirador_rect(base, 3, QPointF(150, 0)).right() == 150
    assert an.mover_tirador_rect(base, 1, QPointF(0, 0)).top() == 0
    esquina = an.mover_tirador_rect(base, 0, QPointF(0, 0))
    assert (esquina.left(), esquina.top()) == (0, 0)


def test_arrastrar_un_tirador_mas_alla_del_ancla_voltea_el_rectangulo():
    resultado = an.mover_tirador_rect(QRectF(10, 10, 100, 100), 3, QPointF(-20, 50))
    assert resultado.left() == -20 and resultado.right() == 10


def test_cada_elemento_admite_solo_lo_que_le_corresponde():
    texto = an.TextItem(QPointF(0, 0), "hola", QFont("Segoe UI", 12), QColor("red"))
    forma = an.RectItem(QRectF(0, 0, 10, 10), QColor("red"), 2)
    linea = an.LineItem(QPointF(0, 0), QPointF(5, 5), QColor("red"), 2)
    assert an.admite(texto, "texto") and not an.admite(forma, "texto")
    assert an.admite(forma, "dash") and an.admite(linea, "dash") and not an.admite(texto, "dash")
    assert an.admite(linea, "caps") and not an.admite(forma, "caps")
    assert not an.admite(texto, "grosor")
    imagen = an.ImageItem(QRectF(0, 0, 10, 10), QImage())
    assert not an.admite(imagen, "color") and not an.admite(imagen, "dash")


def test_tipo_de_elemento_para_la_barra():
    assert an.tipo_de(an.RectItem(QRectF(0, 0, 1, 1), QColor("red"), 1)) == "shape"
    assert an.tipo_de(an.LineItem(QPointF(0, 0), QPointF(1, 1), QColor("red"), 1)) == "line"
    assert an.tipo_de(an.LineItem(QPointF(0, 0), QPointF(1, 1), QColor("red"), 1, "none", "arrow")) == "arrow"
    assert an.tipo_de(an.BrushItem(QPointF(0, 0), QColor("red"), 1)) == "brush"


def test_creacion_con_shift_proporciona_y_con_alt_crece_desde_el_centro():
    forma = an.RectItem(QRectF(), QColor("red"), 1)
    an.arrastrar_creacion(forma, QPointF(100, 100), QPointF(160, 130), shift=True)
    assert forma.rect.width() == forma.rect.height() == 60
    an.arrastrar_creacion(forma, QPointF(100, 100), QPointF(130, 120), alt=True)
    assert forma.rect.center() == QPointF(100, 100)


def test_la_linea_con_shift_salta_de_quince_en_quince_grados():
    linea = an.LineItem(QPointF(0, 0), QPointF(0, 0), QColor("red"), 1)
    an.arrastrar_creacion(linea, QPointF(0, 0), QPointF(100, 3), shift=True)
    assert abs(linea.p2.y()) < 1e-6
    assert round(linea.p2.x()) >= 100


def test_mover_con_shift_se_pega_al_eje():
    forma = an.RectItem(QRectF(0, 0, 10, 10), QColor("red"), 1)
    datos = {"inicio": QPointF(0, 0), "antes": [(forma, an.snapshot(forma))]}
    an.arrastrar_mover(datos, QPointF(50, 4), shift=True)
    assert forma.rect.y() == 0 and forma.rect.x() > 0
    an.arrastrar_mover(datos, QPointF(50, 4), shift=False)
    assert forma.rect.y() == 4


def test_clonar_no_comparte_geometria():
    original = an.RectItem(QRectF(0, 0, 10, 10), QColor("red"), 1)
    copia = an.clonar(original)
    copia.move_by(20, 20)
    assert original.rect.x() == 0 and copia.rect.x() == 20
