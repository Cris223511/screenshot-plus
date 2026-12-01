"""editor de imágenes ya capturadas, en una ventana con scroll.

recibe la imagen en una ventana normal (la captura larga puede medir miles
de píxeles de alto y no cabe en el overlay de pantalla) y ofrece exactamente
las mismas herramientas y la misma lógica que el editor de la captura de
región, porque ambos comparten el motor de anotación: selección múltiple,
edición en conjunto, formas, líneas y flechas, pincel, texto, ocultar
(pixelado o difuminado), borrador, opacidad, deshacer y rehacer.

encima suma lo propio de trabajar sobre una imagen larga: zoom (ajuste para
verla completa, acercar y alejar, y Ctrl + rueda hacia el cursor), una
herramienta de mano para desplazarse cuando se está acercado, y una
herramienta de recorte. la imagen y las anotaciones viven siempre en
coordenadas reales; solo al pintar y al leer el ratón se aplica el zoom, así
el recorte y la exportación trabajan sobre los píxeles reales.
"""

import os

from PySide6.QtCore import QPointF, QRect, QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import (QColor, QGuiApplication, QIcon, QImage,
                           QKeySequence, QPainter, QPen)
from PySide6.QtWidgets import (QFrame, QHBoxLayout, QLabel, QScrollArea,
                               QVBoxLayout, QWidget)

from src import APP_NAME
from src.config import paths
from src.i18n.translator import t
from src.ui.overlays import annotation_tools as an
from src.ui.overlays.annotation_engine import MotorAnotacion
from src.ui.overlays.annotation_toolbar import AnnotationToolbar
from src.ui.themes.theme_manager import theme
from src.ui.widgets.animated_button import AnimatedButton
from src.ui.widgets.icons import icon

# letras que cambian de herramienta, las mismas que en el editor de región
_ATAJOS = {Qt.Key_V: "select", Qt.Key_S: "shape", Qt.Key_L: "line",
           Qt.Key_F: "arrow", Qt.Key_B: "brush", Qt.Key_T: "text",
           Qt.Key_P: "pixelate", Qt.Key_E: "eraser"}

# lado mínimo de la zona de recorte, en píxeles de la imagen
_MIN_RECORTE = 10


class _Canvas(MotorAnotacion, QWidget):
    """el lienzo: la imagen (escalada por el zoom) con las anotaciones."""

    selection_changed = Signal()
    tool_requested = Signal(str)
    zoom_changed = Signal(float)

    def __init__(self, imagen: QImage):
        super().__init__()
        self._iniciar_motor(imagen, 1.0)
        self.setMouseTracking(True)
        self.area: QScrollArea | None = None   # la fija la ventana, para el paneo
        self._pan: dict | None = None

        # zoom: 1.0 es tamaño real. el mínimo lo fija la ventana al abrir, para
        # no poder alejar más allá de "ver todo"
        self.zoom = 1.0
        self.zoom_min = 0.1
        self.zoom_max = 4.0
        self.setFixedSize(imagen.width(), imagen.height())

        # recorte: la zona que quedará al exportar. None es la imagen entera
        self.crop_mode = False
        self.crop_rect: QRectF | None = None
        self._crop_drag: dict | None = None

    # ------------------------------------------------------------------ #
    # lo que el motor pide a este editor

    def _zoom_vista(self) -> float:
        return self.zoom or 1.0

    def _pedir_herramienta(self, nombre: str):
        self.tool_requested.emit(nombre)

    def _seleccion_cambio(self):
        self.selection_changed.emit()

    def _zona_pegado(self) -> QRectF:
        return QRectF(0, 0, self.imagen.width(), self.imagen.height())

    # ------------------------------------------------------------------ #
    # zoom y paneo

    def _img_pos(self, p: QPointF) -> QPointF:
        z = self._zoom_vista()
        return QPointF(p.x() / z, p.y() / z)

    def set_zoom(self, z: float):
        z = max(self.zoom_min, min(self.zoom_max, z))
        if abs(z - self.zoom) < 1e-4:
            return
        self.commit_texto()
        self.zoom = z
        self.setFixedSize(max(1, round(self.imagen.width() * z)),
                          max(1, round(self.imagen.height() * z)))
        self.update()
        self.zoom_changed.emit(z)

    def zoom_hacia(self, nuevo: float, img: QPointF, pos_canvas: QPointF):
        """acerca o aleja manteniendo bajo el cursor el mismo punto de imagen."""
        if self.area is None:
            self.set_zoom(nuevo)
            return
        h = self.area.horizontalScrollBar()
        v = self.area.verticalScrollBar()
        # posición del cursor dentro del viewport, que debe quedar fija
        cvx = pos_canvas.x() - h.value()
        cvy = pos_canvas.y() - v.value()
        self.set_zoom(nuevo)
        h.setValue(round(img.x() * self.zoom - cvx))
        v.setValue(round(img.y() * self.zoom - cvy))

    def wheelEvent(self, e):
        # con ctrl la rueda hace zoom hacia el cursor; sin ctrl, se deja pasar
        # para que el área con scroll se desplace normalmente
        if e.modifiers() & Qt.ControlModifier:
            img = self._img_pos(e.position())
            paso = 1.2 if e.angleDelta().y() > 0 else 1 / 1.2
            self.zoom_hacia(self.zoom * paso, img, e.position())
            e.accept()
        else:
            e.ignore()

    def _iniciar_pan(self, e):
        if self.area is None:
            return
        self._pan = {"pos": e.globalPosition(),
                     "h": self.area.horizontalScrollBar().value(),
                     "v": self.area.verticalScrollBar().value()}
        self.setCursor(Qt.ClosedHandCursor)

    def _mover_pan(self, e):
        delta = e.globalPosition() - self._pan["pos"]
        self.area.horizontalScrollBar().setValue(round(self._pan["h"] - delta.x()))
        self.area.verticalScrollBar().setValue(round(self._pan["v"] - delta.y()))

    # ------------------------------------------------------------------ #
    # recorte

    def _imagen_completa(self) -> QRectF:
        return QRectF(0, 0, self.imagen.width(), self.imagen.height())

    def set_crop_mode(self, activo: bool):
        self.crop_mode = activo
        if activo and self.crop_rect is None:
            self.crop_rect = self._imagen_completa()
        self.setCursor(Qt.CrossCursor if activo else Qt.ArrowCursor)
        self.update()

    def _crop_handles(self) -> list[QPointF]:
        return an.tiradores_rect(self.crop_rect) if self.crop_rect is not None else []

    def _tirador_recorte_en(self, punto: QPointF) -> int | None:
        tolerancia = (an.LADO_TIRADOR + 5) / max(self.zoom, 0.01)
        for i, tirador in enumerate(self._crop_handles()):
            if (tirador - punto).manhattanLength() <= tolerancia:
                return i
        return None

    def _press_crop(self, punto: QPointF):
        indice = self._tirador_recorte_en(punto)
        if indice is not None:
            self._crop_drag = {"modo": "tirador", "indice": indice}
        elif self.crop_rect is not None and self.crop_rect.contains(punto):
            self._crop_drag = {"modo": "mover", "inicio": punto, "rect0": QRectF(self.crop_rect)}
        else:
            self._crop_drag = {"modo": "crear", "origen": punto}
            self.crop_rect = QRectF(punto, punto)

    def _move_crop(self, punto: QPointF):
        if not self._crop_drag:
            return
        ancho, alto = self.imagen.width(), self.imagen.height()
        punto = QPointF(min(max(punto.x(), 0), ancho), min(max(punto.y(), 0), alto))
        modo = self._crop_drag["modo"]
        if modo == "crear":
            self.crop_rect = QRectF(self._crop_drag["origen"], punto).normalized()
        elif modo == "mover":
            delta = punto - self._crop_drag["inicio"]
            r = QRectF(self._crop_drag["rect0"]).translated(delta.x(), delta.y())
            # la zona se mueve sin salirse de la imagen
            r.moveLeft(min(max(r.left(), 0), ancho - r.width()))
            r.moveTop(min(max(r.top(), 0), alto - r.height()))
            self.crop_rect = r
        else:
            self.crop_rect = an.mover_tirador_rect(self.crop_rect, self._crop_drag["indice"], punto)
        self.update()

    def _fin_crop(self):
        self._crop_drag = None
        if self.crop_rect is not None and (self.crop_rect.width() < _MIN_RECORTE
                                           or self.crop_rect.height() < _MIN_RECORTE):
            self.crop_rect = self._imagen_completa()
        self.update()

    def _cursor_crop(self, punto: QPointF):
        indice = self._tirador_recorte_en(punto)
        if indice is not None:
            self.setCursor(an.CURSORES_RECT[indice])
        elif self.crop_rect is not None and self.crop_rect.contains(punto):
            self.setCursor(Qt.OpenHandCursor)
        else:
            self.setCursor(Qt.CrossCursor)

    # ------------------------------------------------------------------ #
    # mouse

    def mousePressEvent(self, e):
        # la mano (o el botón central) desplaza la vista, sin importar la
        # herramienta activa
        if e.button() == Qt.MiddleButton or (e.button() == Qt.LeftButton and self.tool == "hand"):
            self._iniciar_pan(e)
            return
        if e.button() != Qt.LeftButton:
            return
        punto = self._img_pos(e.position())
        if self.crop_mode:
            self._press_crop(punto)
        elif self._editor is not None:
            self.finalizar_texto()
            return
        else:
            mods = e.modifiers()
            self._press_herramienta(punto, bool(mods & Qt.ShiftModifier), bool(mods & Qt.AltModifier))
        self.update()

    def mouseMoveEvent(self, e):
        if self._pan is not None:
            self._mover_pan(e)
            return
        punto = self._img_pos(e.position())
        if self.crop_mode:
            if self._crop_drag:
                self._move_crop(punto)
            else:
                self._cursor_crop(punto)
            return
        mods = e.modifiers()
        if not self._mover_cursor(punto, bool(mods & Qt.ShiftModifier), bool(mods & Qt.AltModifier)):
            self._cursor_hover(punto)

    def _cursor_hover(self, punto: QPointF):
        if self.tool == "hand":
            self.setCursor(Qt.OpenHandCursor)
        elif self.tool != "select":
            self.aplicar_cursor_herramienta()
        elif not self._cursor_sobre_elementos(punto):
            self.setCursor(Qt.ArrowCursor)

    def mouseReleaseEvent(self, e):
        if self._pan is not None:
            self._pan = None
            self.setCursor(Qt.OpenHandCursor if self.tool == "hand" else Qt.ArrowCursor)
            return
        if e.button() != Qt.LeftButton:
            return
        if self.crop_mode:
            self._fin_crop()
            return
        self._soltar()

    def mouseDoubleClickEvent(self, e):
        if self.crop_mode or self.tool == "hand":
            return
        punto = self._img_pos(e.position())
        for item in reversed(self.items):
            if isinstance(item, an.TextItem) and item.contains(punto):
                self.abrir_editor_texto(punto, existente=item)
                return

    def leaveEvent(self, e):
        self._salir_del_lienzo()
        super().leaveEvent(e)

    # ------------------------------------------------------------------ #

    def exportar(self) -> QImage:
        self.commit_texto()
        salida = self.imagen.copy()
        pintor = QPainter(salida)
        pintor.setRenderHint(QPainter.Antialiasing)
        pintor.setRenderHint(QPainter.TextAntialiasing)
        for item in self.items:
            an.paint_item(pintor, item)
        pintor.end()
        if self.crop_rect is not None:
            r = self.crop_rect.intersected(QRectF(0, 0, salida.width(), salida.height()))
            recorte = QRect(round(r.x()), round(r.y()), round(r.width()), round(r.height()))
            if (recorte.width() >= 1 and recorte.height() >= 1
                    and (recorte.width() < salida.width() or recorte.height() < salida.height())):
                salida = salida.copy(recorte)
        return salida

    def paintEvent(self, _):
        z = self.zoom
        acento = QColor(theme.accent())
        pintor = QPainter(self)
        pintor.setRenderHint(QPainter.Antialiasing)
        # todo se pinta en coordenadas de la imagen bajo la escala del zoom;
        # los trazos y cuadraditos de agarre compensan el zoom para verse del
        # mismo tamaño en pantalla
        pintor.scale(z, z)
        pintor.drawImage(0, 0, self.imagen)
        for item in self.items:
            an.paint_item(pintor, item)
        if self.crop_mode:
            if self.crop_rect is not None:
                self._pintar_recorte(pintor, acento, z)
        else:
            self._pintar_cursor_pincel(pintor)
            an.pintar_seleccion(pintor, self.seleccion, acento, z)
            self._pintar_banda(pintor, acento, z)
        pintor.end()

    def _pintar_recorte(self, pintor: QPainter, acento: QColor, z: float):
        r = self.crop_rect
        velo = QColor(0, 0, 0, 110)
        w, h = self.imagen.width(), self.imagen.height()
        pintor.fillRect(QRectF(0, 0, w, r.top()), velo)
        pintor.fillRect(QRectF(0, r.bottom(), w, h - r.bottom()), velo)
        pintor.fillRect(QRectF(0, r.top(), r.left(), r.height()), velo)
        pintor.fillRect(QRectF(r.right(), r.top(), w - r.right(), r.height()), velo)
        pintor.setPen(QPen(acento, 1.6 / z))
        pintor.setBrush(Qt.NoBrush)
        pintor.drawRect(r)
        an.pintar_tiradores(pintor, self._crop_handles(), acento, z)


class EditorWindow(QWidget):
    copied = Signal(QImage)
    save_requested = Signal(QImage)
    closed = Signal()

    def __init__(self, imagen: QImage):
        super().__init__(None)
        self.setObjectName("ventanaEditor")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setWindowTitle(f'{t("editor.title")} · {APP_NAME}')
        self.setWindowIcon(QIcon(paths.resource_path(os.path.join("assets", "logo", "logo-circle.png"))))
        self.setAttribute(Qt.WA_DeleteOnClose, True)
        self._ajuste_hecho = False

        columna = QVBoxLayout(self)
        columna.setContentsMargins(10, 10, 10, 10)
        columna.setSpacing(8)

        self._canvas = _Canvas(imagen)
        self._barra = AnnotationToolbar(self)
        self._conectar_barra()

        fila_superior = QHBoxLayout()
        fila_superior.setContentsMargins(0, 0, 0, 0)
        fila_superior.setSpacing(8)
        fila_superior.addWidget(self._barra, 0, Qt.AlignTop)
        fila_superior.addStretch()
        fila_superior.addLayout(self._controles())
        columna.addLayout(fila_superior)

        self._area = QScrollArea()
        self._area.setFrameShape(QFrame.NoFrame)
        self._area.setWidget(self._canvas)
        self._area.setAlignment(Qt.AlignCenter)
        self._canvas.area = self._area
        columna.addWidget(self._area)

        self._aplicar_tema()
        theme.theme_changed.connect(self._aplicar_tema)

        pantalla = QGuiApplication.primaryScreen().availableGeometry()
        ancho = min(1040, int(pantalla.width() * 0.9))
        alto = min(760, int(pantalla.height() * 0.9))
        self.resize(max(ancho, self._barra.sizeHint().width() + 260), max(alto, 460))

    def _controles(self) -> QHBoxLayout:
        fila = QHBoxLayout()
        fila.setSpacing(4)
        fila.setAlignment(Qt.AlignTop)

        def boton(nombre_icono: str, tooltip: str, marcable: bool = False) -> AnimatedButton:
            b = AnimatedButton()
            b.setIcon(icon(nombre_icono, theme.icon_color()))
            b.setIconSize(QSize(20, 20))
            b.setToolTip(tooltip)
            b.setCheckable(marcable)
            b.setCursor(Qt.PointingHandCursor)
            fila.addWidget(b)
            return b

        self._btn_mano = boton("hand", t("tool.hand") + "  (H)", True)
        self._btn_mano.toggled.connect(self._alternar_mano)
        self._btn_recorte = boton("crop", t("tool.crop"), True)
        self._btn_recorte.toggled.connect(self._alternar_recorte)

        separador = QFrame()
        separador.setFrameShape(QFrame.VLine)
        separador.setStyleSheet("color: rgba(128,128,128,60);")
        fila.addWidget(separador)

        boton("zoom-out", t("tool.zoom_out")).clicked.connect(
            lambda: self._canvas.set_zoom(self._canvas.zoom / 1.25))
        self._lbl_zoom = QLabel("100%")
        self._lbl_zoom.setObjectName("secundario")
        self._lbl_zoom.setAlignment(Qt.AlignCenter)
        self._lbl_zoom.setMinimumWidth(44)
        fila.addWidget(self._lbl_zoom)
        boton("zoom-in", t("tool.zoom_in")).clicked.connect(
            lambda: self._canvas.set_zoom(self._canvas.zoom * 1.25))

        self._canvas.zoom_changed.connect(
            lambda z: self._lbl_zoom.setText(f"{round(z * 100)}%"))
        return fila

    def showEvent(self, e):
        super().showEvent(e)
        if not self._ajuste_hecho:
            self._ajuste_hecho = True
            QTimer.singleShot(0, self._ajustar_a_ventana)

    def _ajustar_a_ventana(self):
        vp = self._area.viewport().size()
        iw, ih = self._canvas.imagen.width(), self._canvas.imagen.height()
        if iw <= 0 or ih <= 0:
            return
        ajuste = min((vp.width() - 8) / iw, (vp.height() - 8) / ih, 1.0)
        self._canvas.zoom_min = max(0.05, ajuste)
        self._canvas.zoom = 0.0
        self._canvas.set_zoom(ajuste)

    def _aplicar_tema(self):
        # el fondo de la zona con scroll (los márgenes alrededor de la imagen)
        # se pinta según el tema, para que el editor entero se vea coherente
        fondo = "#12161e" if theme.theme == "dark" else "#eef1f6"
        self._area.setStyleSheet(f"QScrollArea {{ background: {fondo}; border: none; }}")
        self._area.viewport().setStyleSheet(f"background: {fondo};")
        # los botones propios (mano y recorte) vuelven a pedir su ícono con
        # el color del tema nuevo
        for b, ic in ((self._btn_mano, "hand"), (self._btn_recorte, "crop")):
            b.setIcon(icon(ic, theme.icon_color()))

    def _alternar_mano(self, activo: bool):
        c = self._canvas
        if activo:
            self._btn_recorte.setChecked(False)
            self._barra.clear_tools()
            c.commit_texto()
            c.tool = "hand"
            c.seleccion = []
            c.setCursor(Qt.OpenHandCursor)
            c.update()
        elif c.tool == "hand":
            self._barra.activate("select")

    def _alternar_recorte(self, activo: bool):
        if activo:
            self._btn_mano.setChecked(False)
        self._canvas.set_crop_mode(activo)

    def _cambiar_tool(self, nombre: str):
        # elegir una herramienta de la barra apaga la mano y el recorte
        self._btn_mano.setChecked(False)
        self._btn_recorte.setChecked(False)
        self._canvas.cambiar_herramienta(nombre)

    def _conectar_barra(self):
        b, c = self._barra, self._canvas
        b.tool_changed.connect(self._cambiar_tool)
        b.shape_changed.connect(lambda f: setattr(c, "forma", f))
        b.color_changed.connect(c.aplicar_color)
        b.width_changed.connect(c.aplicar_grosor)
        b.dash_changed.connect(c.aplicar_dash)
        b.cap_start_changed.connect(lambda v: c.aplicar_cap("cap_start", v))
        b.cap_end_changed.connect(lambda v: c.aplicar_cap("cap_end", v))
        b.opacity_changed.connect(c.aplicar_opacidad)
        b.font_changed.connect(c.aplicar_fuente)
        b.font_size_changed.connect(c.aplicar_tamano)
        b.bold_toggled.connect(lambda v: c.aplicar_estilo_fuente("setBold", v))
        b.italic_toggled.connect(lambda v: c.aplicar_estilo_fuente("setItalic", v))
        b.pixel_mode_changed.connect(lambda m: c.aplicar_pixel("mode", m))
        b.pixel_amount_changed.connect(lambda v: c.aplicar_pixel("amount", v))
        b.pixel_size_changed.connect(lambda v: c.aplicar_pixel("size", v))
        b.eraser_size_changed.connect(c.aplicar_borrador)
        b.undo_clicked.connect(c.deshacer)
        b.redo_clicked.connect(c.rehacer)
        b.clear_clicked.connect(c.limpiar)
        b.copy_clicked.connect(self._copiar)
        b.save_clicked.connect(self._guardar)
        b.cancel_clicked.connect(self.close)
        c.selection_changed.connect(self._configurar_barra)
        c.tool_requested.connect(self._barra.activate)

    def _configurar_barra(self):
        sel = self._canvas.seleccion
        if len(sel) == 1:
            self._barra.configure(an.tipo_de(sel[0]), sel[0])
        elif len(sel) > 1:
            self._barra.configure_multi(sel)
        else:
            self._barra.configure(self._canvas.tool, None)

    def _copiar(self):
        self.copied.emit(self._canvas.exportar())
        self.close()

    def _guardar(self):
        self.save_requested.emit(self._canvas.exportar())

    def keyPressEvent(self, e):
        c = self._canvas
        if e.matches(QKeySequence.Copy):
            self._copiar()
        elif e.matches(QKeySequence.Save):
            self._guardar()
        elif e.matches(QKeySequence.Undo):
            c.deshacer()
        elif e.matches(QKeySequence.Redo):
            c.rehacer()
        elif e.matches(QKeySequence.Paste):
            c.pegar_imagen()
        elif e.key() == Qt.Key_Delete and c.seleccion:
            c.borrar_seleccion()
        elif e.key() == Qt.Key_H:
            self._btn_mano.setChecked(True)
        elif e.key() in _ATAJOS and not (e.modifiers() & (Qt.ControlModifier | Qt.AltModifier)):
            self._barra.activar_por_atajo(_ATAJOS[e.key()])
        elif e.key() == Qt.Key_Escape:
            if c.editando_texto:
                c.finalizar_texto()
            elif self._btn_recorte.isChecked():
                self._btn_recorte.setChecked(False)
            elif self._btn_mano.isChecked():
                self._barra.activate("select")
            else:
                self.close()
        else:
            super().keyPressEvent(e)

    def closeEvent(self, e):
        self.closed.emit()
        super().closeEvent(e)
