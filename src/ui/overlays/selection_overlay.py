"""overlay de captura de región: pantalla congelada, selección y edición.

cubre todos los monitores con una foto de la pantalla, deja recortar la
zona arrastrando y abre debajo la barra para anotarla. la selección y cada
anotación se pueden mover y redimensionar, y sus propiedades se editan en
vivo. ctrl+c copia, ctrl+s guarda, ctrl+z deshace y esc cancela; el
resultado sale por señales y la app resuelve portapapeles y guardado.

las anotaciones las maneja el motor compartido con el editor de ventana;
este archivo conserva lo propio del overlay: la fase de selección con su lupa, el
recorte con sus tiradores y líneas guía, y la ubicación de la barra.
"""

from PySide6.QtCore import (QEasingCurve, QPointF, QPropertyAnimation, QRect,
                            QRectF, Qt, QTimer, Signal)
from PySide6.QtGui import (QColor, QFont, QGuiApplication, QImage,
                           QKeySequence, QPainter, QPainterPath, QPen)
from PySide6.QtWidgets import QGraphicsOpacityEffect, QWidget

from src.core import capture
from src.i18n.translator import t
from src.ui.overlays import annotation_tools as an
from src.ui.overlays.annotation_engine import MotorAnotacion
from src.ui.overlays.annotation_toolbar import AnnotationToolbar
from src.ui.overlays.discard_dialog import confirmar_descarte
from src.ui.themes.theme_manager import theme
from src.ui.widgets.icons import icon

# lado mínimo del recorte, en píxeles lógicos
_MIN_SEL = 30
# lado mínimo para dar por buena una selección recién arrastrada
_MIN_SEL_NUEVA = 5

# letras que cambian de herramienta al vuelo, al estilo de los editores de
# siempre; V vuelve a selección, lista para tomar y arrastrar
_ATAJOS_TOOL = {Qt.Key_V: "select", Qt.Key_S: "shape", Qt.Key_L: "line",
                Qt.Key_F: "arrow", Qt.Key_B: "brush", Qt.Key_T: "text",
                Qt.Key_P: "pixelate", Qt.Key_E: "eraser"}

# medidas de la lupa: lado del recuadro, píxeles lógicos que abarca a lo
# ancho, separación respecto del cursor y alto de la etiqueta de abajo
_LUPA_LADO = 132
_LUPA_MUESTRA = 22
_LUPA_MARGEN = 24
_LUPA_ETIQUETA = 26


class SelectionOverlay(MotorAnotacion, QWidget):
    copied = Signal(QImage)
    save_requested = Signal(QImage)
    closed = Signal()

    def __init__(self, preset=None):
        """preset permite arrancar con la zona ya elegida.

        las capturas de pantalla completa y de ventana activa pasan por el
        mismo editor que la de región: llegan con "full" o con el
        rectángulo físico de la ventana, la selección aparece hecha y la
        barra de herramientas sale de inmediato. el usuario puede ajustar
        la zona, anotar y decidir si copia o guarda, todo igual.
        """
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_DeleteOnClose, True)
        self.setMouseTracking(True)
        # sin foco de teclado, el esc de la fase de selección no llegaba
        # hasta el primer clic; con esto responde desde que aparece
        self.setFocusPolicy(Qt.StrongFocus)

        # la foto congelada de todos los monitores, en resolución física
        self._iniciar_motor(capture.grab_virtual_screen(), capture.device_pixel_ratio())
        geometria = QGuiApplication.primaryScreen().virtualGeometry()
        self.setGeometry(geometria)

        self._fase = "seleccionando"          # seleccionando | editando
        self._sel = self._zona_inicial(preset, geometria)
        if preset is not None and self._sel.width() >= _MIN_SEL_NUEVA and self._sel.height() >= _MIN_SEL_NUEVA:
            self._fase = "editando"
        self._origen: QPointF | None = None
        self._cursor: QPointF | None = None   # posición para la lupa de zoom
        self._guia: tuple | None = None       # (x, y) de las líneas guía al redimensionar

        self._barra = AnnotationToolbar(self, opciones_flotantes=True)
        self._barra.hide()
        self._conectar_barra()
        self.setCursor(Qt.CrossCursor)
        if self._fase == "editando":
            self.aplicar_cursor_herramienta()

    def _zona_inicial(self, preset, geometria: QRect) -> QRectF:
        """la selección con la que arranca el overlay, según el preset."""
        pantalla = QRectF(0, 0, geometria.width(), geometria.height())
        if preset == "full":
            return pantalla
        if preset is None:
            return QRectF()
        # un rectángulo físico de ventana se traduce a las coordenadas
        # lógicas del overlay, recortado a la pantalla por si la ventana
        # cuelga fuera del borde
        logico = QRectF(preset.x() / self._dpr - geometria.x(), preset.y() / self._dpr - geometria.y(),
                        preset.width() / self._dpr, preset.height() / self._dpr)
        return logico.intersected(pantalla)

    # ------------------------------------------------------------------ #
    # lo que el motor pide a este editor

    def _zona_dibujo(self) -> QRectF:
        return self._sel

    def _zona_pegado(self) -> QRectF:
        return self._sel

    def _pedir_herramienta(self, nombre: str):
        self._barra.activate(nombre)

    def _seleccion_cambio(self):
        """acomoda la barra de opciones según lo que haya seleccionado: las
        de un elemento, las comunes de varios, o las de la herramienta."""
        if len(self.seleccion) == 1:
            it = self.seleccion[0]
            self._barra.configure(an.tipo_de(it), it)
        elif len(self.seleccion) > 1:
            self._barra.configure_multi(self.seleccion)
        else:
            self._barra.configure(self.tool)

    # ------------------------------------------------------------------ #
    # ciclo de vida

    def showEvent(self, e):
        super().showEvent(e)
        # se reclama el foco de teclado apenas aparece, así el esc cancela
        # aunque todavía no se haya tocado nada con el mouse. cuando la captura
        # se dispara desde otra app (el navegador), windows no cede el foco sin
        # más: el forzado engancha la entrada del hilo activo y trae el overlay
        # de verdad al frente, para que el esc responda a la primera siempre
        self.activateWindow()
        self.setFocus()
        capture.force_foreground(int(self.winId()))
        # una segunda pasada apenas termina de mapearse la ventana asegura el
        # foco incluso si la primera llegó demasiado pronto
        QTimer.singleShot(0, lambda: capture.force_foreground(int(self.winId())))
        # con selección preestablecida, la barra aparece apenas el overlay
        # está en pantalla; el retraso de cero cede el turno al layout
        if self._fase == "editando" and not self._barra.isVisible():
            QTimer.singleShot(0, self._mostrar_barra)

    def _conectar_barra(self):
        b = self._barra
        b.layout_changed.connect(self._posicionar_opciones)
        b.tool_changed.connect(self.cambiar_herramienta)
        b.shape_changed.connect(lambda f: setattr(self, "forma", f))
        b.color_changed.connect(self.aplicar_color)
        b.width_changed.connect(self.aplicar_grosor)
        b.dash_changed.connect(self.aplicar_dash)
        b.cap_start_changed.connect(lambda c: self.aplicar_cap("cap_start", c))
        b.cap_end_changed.connect(lambda c: self.aplicar_cap("cap_end", c))
        b.opacity_changed.connect(self.aplicar_opacidad)
        b.font_changed.connect(self.aplicar_fuente)
        b.font_size_changed.connect(self.aplicar_tamano)
        b.bold_toggled.connect(lambda v: self.aplicar_estilo_fuente("setBold", v))
        b.italic_toggled.connect(lambda v: self.aplicar_estilo_fuente("setItalic", v))
        b.pixel_mode_changed.connect(lambda m: self.aplicar_pixel("mode", m))
        b.pixel_amount_changed.connect(lambda v: self.aplicar_pixel("amount", v))
        b.pixel_size_changed.connect(lambda v: self.aplicar_pixel("size", v))
        b.eraser_size_changed.connect(self.aplicar_borrador)
        b.undo_clicked.connect(self.deshacer)
        b.redo_clicked.connect(self.rehacer)
        b.clear_clicked.connect(self.limpiar)
        b.copy_clicked.connect(self._copiar)
        b.save_clicked.connect(self._guardar)
        b.cancel_clicked.connect(self._cancelar)

    def _cancelar(self):
        """salir de la captura pidiendo confirmación si hay algo dibujado."""
        if confirmar_descarte(bool(self.items)):
            self.close()

    def closeEvent(self, e):
        self.closed.emit()
        super().closeEvent(e)

    # ------------------------------------------------------------------ #
    # salida

    def _copiar(self):
        imagen = self._exportar()
        if not imagen.isNull():
            self.copied.emit(imagen)
        self.close()

    def _guardar(self):
        # se exporta y se avisa a la app; el diálogo de guardar aparece encima.
        # si el usuario confirma, la app cierra este overlay al terminar; si
        # cancela el diálogo, la edición sigue tal cual sobre la misma captura
        imagen = self._exportar()
        if not imagen.isNull():
            self.save_requested.emit(imagen)

    def _exportar(self) -> QImage:
        """imagen final: el recorte a resolución nativa más las anotaciones.

        el pintor se escala al factor de la pantalla y se corre al origen de
        la selección; los elementos, que viven en coordenadas lógicas, caen
        exactos sobre los píxeles físicos.
        """
        self.commit_texto()
        if self._sel.width() < 1 or self._sel.height() < 1:
            return QImage()
        fisico = QRect(round(self._sel.x() * self._dpr), round(self._sel.y() * self._dpr),
                       round(self._sel.width() * self._dpr), round(self._sel.height() * self._dpr))
        salida = self.imagen.copy(fisico)
        pintor = QPainter(salida)
        pintor.setRenderHint(QPainter.Antialiasing)
        pintor.setRenderHint(QPainter.TextAntialiasing)
        pintor.scale(self._dpr, self._dpr)
        pintor.translate(-self._sel.x(), -self._sel.y())
        for item in self.items:
            an.paint_item(pintor, item)
        pintor.end()
        return salida

    # ------------------------------------------------------------------ #
    # mouse

    def mousePressEvent(self, e):
        if e.button() != Qt.LeftButton:
            return
        punto = QPointF(e.position())

        if self._fase == "seleccionando":
            self._origen = punto
            self._sel = QRectF(punto, punto)
            self._guia = (punto.x(), punto.y())
            self.update()
            return

        if self._editor is not None:
            # el clic afuera confirma el texto y lo deja seleccionado
            self.finalizar_texto()
            return

        mods = e.modifiers()
        self._press_herramienta(punto, bool(mods & Qt.ShiftModifier), bool(mods & Qt.AltModifier))
        self.update()

    def _press_seleccion(self, punto: QPointF, shift: bool = False, alt: bool = False):
        """con la herramienta de selección, el clic resuelve en orden: un
        tirador del elemento único, el agarre para mover el recorte, un
        elemento para tomarlo, un tirador del recorte para redimensionarlo,
        o el vacío para trazar un recuadro elástico.

        el recorte no se mueve arrastrando su interior sino por el agarre,
        así no se corre sin querer al ir a duplicar con alt."""
        if (self._tomar_tirador(punto) or self._tomar_agarre(punto)
                or self._tomar_objetivo(punto, shift, alt)
                or self._tomar_tirador_recorte(punto, shift)):
            return
        self._iniciar_banda(punto, shift)

    def _tomar_agarre(self, punto: QPointF) -> bool:
        if not self._grip_mover().contains(punto):
            return False
        self._arrastre = {"modo": "sel_mover", "desde": punto}
        return True

    def _tirador_recorte_en(self, punto: QPointF) -> int | None:
        for i, tirador in enumerate(an.tiradores_rect(self._sel)):
            if (tirador - punto).manhattanLength() <= an.TOLERANCIA_TIRADOR:
                return i
        return None

    def _tomar_tirador_recorte(self, punto: QPointF, shift: bool) -> bool:
        indice = self._tirador_recorte_en(punto)
        if indice is None:
            return False
        if not shift:
            self.seleccion = []
            self._seleccion_cambio()
        # se guarda el recorte de partida para redimensionar contra un ancla
        # fija, así se puede voltear al pasarse de largo. la lupa y las
        # líneas guía aparecen desde el primer instante del arrastre
        self._arrastre = {"modo": "sel_tirador", "indice": indice, "rect0": QRectF(self._sel)}
        self._cursor = punto
        self._guia = self._bordes_en_movimiento(indice, self._sel)
        return True

    def mouseMoveEvent(self, e):
        punto = QPointF(e.position())

        if self._fase == "seleccionando":
            # la lupa sigue al cursor tanto antes como durante el arrastre
            self._cursor = punto
            if self._origen is not None:
                self._sel = QRectF(self._origen, punto).normalized()
                # mientras se traza la zona, la cruz sigue a la esquina que se
                # arrastra, igual que al cambiar el tamaño de una ya hecha
                self._guia = (punto.x(), punto.y())
            self.update()
            return

        modo = self._arrastre["modo"] if self._arrastre else None
        if modo in ("sel_mover", "sel_tirador"):
            self._mover_recorte(modo, punto)
            return
        mods = e.modifiers()
        if not self._mover_cursor(punto, bool(mods & Qt.ShiftModifier), bool(mods & Qt.AltModifier)):
            self._actualizar_cursor_hover(punto)

    def _mover_recorte(self, modo: str, punto: QPointF):
        if modo == "sel_mover":
            movida = self._sel.translated(punto - self._arrastre["desde"])
            # la selección se queda dentro de la pantalla, nunca a medias
            if self.rect().contains(movida.toRect()):
                self._sel = movida
                self._arrastre["desde"] = punto
        else:
            self._redimensionar_seleccion(self._arrastre["indice"], punto)
            self._cursor = punto
        # la barra acompaña el movimiento en vivo, no solo al soltar
        self._posicionar_barra()
        self.update()

    def _actualizar_cursor_hover(self, punto: QPointF):
        """con la herramienta de selección, el cursor anticipa qué se puede
        agarrar. con las demás se queda la cruz de dibujo."""
        if self.tool != "select":
            return
        if self._grip_mover().contains(punto):
            self.setCursor(Qt.SizeAllCursor)
            return
        if self._cursor_sobre_elementos(punto):
            return
        indice = self._tirador_recorte_en(punto)
        self.setCursor(an.CURSORES_RECT[indice] if indice is not None else Qt.ArrowCursor)

    @staticmethod
    def _bordes_en_movimiento(indice: int, rect: QRectF) -> tuple:
        """la posición (x, y) de los bordes que mueve un tirador del recorte;
        None en el eje que ese tirador no toca. sirve para las líneas guía."""
        x = rect.left() if indice in (0, 6, 7) else rect.right() if indice in (2, 3, 4) else None
        y = rect.top() if indice in (0, 1, 2) else rect.bottom() if indice in (4, 5, 6) else None
        return x, y

    def _redimensionar_seleccion(self, indice: int, pos: QPointF):
        """mueve el borde o esquina que se arrastra dejando el opuesto de
        ancla. si el mouse se pasa del ancla, el recorte se voltea y crece
        hacia ese lado; nunca baja de un tamaño mínimo, así no se traba."""
        r0 = self._arrastre.get("rect0", self._sel)
        # el cursor se limita a la pantalla para no salirse del área
        px = max(0.0, min(pos.x(), float(self.width())))
        py = max(0.0, min(pos.y(), float(self.height())))

        def con_minimo(movil, ancla):
            # el borde móvil no puede acercarse al ancla más que el mínimo;
            # si el mouse cruza el ancla, salta al otro lado y crece
            if abs(movil - ancla) < _MIN_SEL:
                return ancla - _MIN_SEL if movil <= ancla else ancla + _MIN_SEL
            return movil

        izq = con_minimo(px, r0.right()) if indice in (0, 6, 7) else r0.left()
        der = con_minimo(px, r0.left()) if indice in (2, 3, 4) else r0.right()
        arr = con_minimo(py, r0.bottom()) if indice in (0, 1, 2) else r0.top()
        aba = con_minimo(py, r0.top()) if indice in (4, 5, 6) else r0.bottom()

        self._sel = QRectF(QPointF(izq, arr), QPointF(der, aba)).normalized()
        self._guia = (izq if indice in (0, 6, 7) else der if indice in (2, 3, 4) else None,
                      arr if indice in (0, 1, 2) else aba if indice in (4, 5, 6) else None)

    def mouseReleaseEvent(self, e):
        if e.button() != Qt.LeftButton:
            return

        if self._fase == "seleccionando":
            self._origen = None
            self._guia = None
            if self._sel.width() >= _MIN_SEL_NUEVA and self._sel.height() >= _MIN_SEL_NUEVA:
                self._fase = "editando"
                self._cursor = None
                self.aplicar_cursor_herramienta()
                self._mostrar_barra()
            self.update()
            return

        if self._arrastre and self._arrastre["modo"] in ("sel_mover", "sel_tirador"):
            # tras mover o agrandar la selección, la barra se reacomoda y
            # la lupa y las líneas guía desaparecen
            self._cursor = None
            self._guia = None
            self._posicionar_barra()
        self._soltar()

    def mouseDoubleClickEvent(self, e):
        if self._fase != "editando":
            return
        punto = QPointF(e.position())
        for item in reversed(self.items):
            if isinstance(item, an.TextItem) and item.contains(punto):
                self.abrir_editor_texto(punto, existente=item)
                return

    def leaveEvent(self, e):
        self._salir_del_lienzo()
        super().leaveEvent(e)

    # ------------------------------------------------------------------ #
    # teclado

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Escape:
            if self._editor is not None:
                # esc confirma y selecciona el texto en lugar de tirarlo
                self.finalizar_texto()
                return
            self._cancelar()
        elif (self._editor is None and e.key() in _ATAJOS_TOOL
              and not (e.modifiers() & (Qt.ControlModifier | Qt.AltModifier))):
            # la letra sola cambia de herramienta; con el texto abierto no,
            # para poder escribir esas letras
            if self._fase == "editando":
                self._barra.activar_por_atajo(_ATAJOS_TOOL[e.key()])
        elif e.matches(QKeySequence.Copy):
            self._copiar()
        elif e.matches(QKeySequence.Save):
            self._guardar()
        elif e.matches(QKeySequence.Undo):
            self.deshacer()
        elif e.matches(QKeySequence.Redo):
            self.rehacer()
        elif e.matches(QKeySequence.Paste):
            self.pegar_imagen()
        elif e.key() == Qt.Key_Delete and self.seleccion:
            self.borrar_seleccion()
        else:
            super().keyPressEvent(e)

    # ------------------------------------------------------------------ #
    # barra de herramientas

    def _posicionar_barra(self):
        """la barra vive pegada bajo la selección; si no hay lugar abajo se
        acomoda arriba. cuando tampoco cabe arriba (selección muy alta o
        pegada a los bordes) pasa a vertical y se planta a un costado."""
        # primero se prueba horizontal, la forma preferida
        self._barra.orientar(False)
        self._barra.adjustSize()
        alto, ancho = self._barra.height(), self._barra.width()
        cabe_abajo = self._sel.bottom() + alto + 10 <= self.height()
        cabe_arriba = self._sel.top() - alto - 10 >= 0
        if cabe_abajo or cabe_arriba:
            x = min(max(self._sel.left(), 0), self.width() - ancho - 8)
            y = self._sel.bottom() + 8 if cabe_abajo else self._sel.top() - alto - 8
            self._barra.move(int(x), int(y))
            self._posicionar_opciones()
            return

        # sin lugar arriba ni abajo, la barra se vuelve columna a un lado
        self._barra.orientar(True)
        self._barra.adjustSize()
        alto, ancho = self._barra.height(), self._barra.width()
        # se prefiere el lado derecho de la selección; si no entra, el izquierdo
        if self._sel.right() + ancho + 10 <= self.width():
            x = self._sel.right() + 8
        elif self._sel.left() - ancho - 10 >= 0:
            x = self._sel.left() - ancho - 8
        else:
            # ninguno de los dos lados: se pega al borde con más espacio
            x = self.width() - ancho - 8 if self._sel.center().x() < self.width() / 2 else 8
        y = min(max(self._sel.top(), 8), self.height() - alto - 8)
        self._barra.move(int(x), int(y))
        self._posicionar_opciones()

    def _posicionar_opciones(self):
        """la ventanita de opciones flota justo debajo de la barra. solo asoma
        en edición y cuando la herramienta tiene algo que ofrecer."""
        self._posicionar_figuras()
        ctx = self._barra.panel_opciones
        if self._fase != "editando" or not self._barra.isVisible() or not self._barra.hay_opciones:
            ctx.hide()
            return
        ctx.adjustSize()
        ancho, alto = ctx.width(), ctx.height()
        # nunca fuera de pantalla
        x = min(max(8, self._barra.x()), self.width() - ancho - 8)
        y = self._barra.y() + self._barra.height() + 6
        if y + alto + 8 > self.height():
            # sin lugar debajo, se coloca encima de la barra
            y = self._barra.y() - alto - 6
        ctx.move(int(x), int(max(8, y)))
        ctx.show()
        ctx.raise_()

    def _posicionar_figuras(self):
        """la barrita de figuras va justo encima de la barra de herramientas;
        si arriba no hay lugar, cae debajo de la barra."""
        panel = self._barra.panel_figuras
        if self._fase != "editando" or not self._barra.isVisible() or not self._barra.selector_visible():
            panel.hide()
            return
        panel.adjustSize()
        x = min(max(8, self._barra.x()), self.width() - panel.width() - 8)
        y = self._barra.y() - panel.height() - 6
        if y < 8:
            y = self._barra.y() + self._barra.height() + 6
        panel.move(int(x), int(y))
        panel.show()
        panel.raise_()

    def _mostrar_barra(self):
        self._posicionar_barra()
        efecto = QGraphicsOpacityEffect(self._barra)
        self._barra.setGraphicsEffect(efecto)
        self._barra.show()
        self._posicionar_opciones()
        animacion = QPropertyAnimation(efecto, b"opacity", self._barra)
        animacion.setDuration(180)
        animacion.setStartValue(0.0)
        animacion.setEndValue(1.0)
        animacion.setEasingCurve(QEasingCurve.OutCubic)
        animacion.start(QPropertyAnimation.DeleteWhenStopped)

    # ------------------------------------------------------------------ #
    # pintura

    def paintEvent(self, _):
        pintor = QPainter(self)
        pintor.setRenderHint(QPainter.Antialiasing)
        pintor.drawImage(self.rect(), self.imagen)
        self._pintar_velo(pintor)

        if self._fase == "seleccionando":
            self._pintar_pista(pintor)
        else:
            self._pintar_edicion(pintor)

        # la lupa y las líneas guía acompañan tanto al trazado inicial de la
        # zona como al cambio de tamaño de una ya hecha (la lupa además sigue
        # al cursor antes de empezar a arrastrar)
        if self._guia is not None:
            self._pintar_guias(pintor)
        if self._cursor is not None:
            self._pintar_lupa(pintor, self._cursor)
        pintor.end()

    def _pintar_velo(self, pintor: QPainter):
        """el velo oscuro cubre todo menos la selección, que queda limpia."""
        velo = QColor(0, 0, 0, 110)
        s = self._sel
        if not (s.isValid() and s.width() > 0):
            pintor.fillRect(self.rect(), velo)
            return
        pintor.fillRect(QRectF(0, 0, self.width(), s.top()), velo)
        pintor.fillRect(QRectF(0, s.bottom(), self.width(), self.height() - s.bottom()), velo)
        pintor.fillRect(QRectF(0, s.top(), s.left(), s.height()), velo)
        pintor.fillRect(QRectF(s.right(), s.top(), self.width() - s.right(), s.height()), velo)
        pintor.setPen(QPen(QColor(theme.accent()), 1.6))
        pintor.setBrush(Qt.NoBrush)
        pintor.drawRect(s)
        self._pintar_medidas(pintor)

    def _pintar_edicion(self, pintor: QPainter):
        acento = QColor(theme.accent())
        pintor.save()
        pintor.setClipRect(self._sel)
        for item in self.items:
            an.paint_item(pintor, item)
        pintor.restore()

        if self.tool == "select":
            # el recorte muestra siempre sus tiradores para agrandarlo y el
            # agarre para moverlo
            an.pintar_tiradores(pintor, an.tiradores_rect(self._sel), acento)
            self._pintar_grip(pintor)

        an.pintar_seleccion(pintor, self.seleccion, acento)
        self._pintar_banda(pintor, acento)

        # el círculo de tamaño (ocultar y borrador) se recorta a la selección
        # para que nunca asome nada sobre el velo de afuera
        pintor.save()
        pintor.setClipRect(self._sel)
        self._pintar_cursor_pincel(pintor)
        pintor.restore()

    def _pintar_medidas(self, pintor: QPainter):
        """chip con el tamaño real de la captura, en píxeles físicos."""
        # el save/restore evita dejar el brush oscuro puesto y que luego un
        # trazo cerrado lo herede y se rellene
        pintor.save()
        texto = f"{round(self._sel.width() * self._dpr)} × {round(self._sel.height() * self._dpr)}"
        pintor.setFont(QFont("Segoe UI", 9))
        medidas = pintor.fontMetrics().boundingRect(texto).adjusted(-8, -4, 8, 4)
        # con la herramienta de selección, el chip se corre a la derecha del
        # agarre de mover para no quedar uno encima del otro
        x = self._grip_mover().right() + 8 if self.tool == "select" else self._sel.left()
        y = self._sel.top() - medidas.height() - 6
        if y < 0:
            y = self._sel.top() + 6
        chip = QRectF(x, y, medidas.width(), medidas.height())
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(QColor(0, 0, 0, 170))
        pintor.drawRoundedRect(chip, 5, 5)
        pintor.setPen(QColor("#ffffff"))
        pintor.drawText(chip, Qt.AlignCenter, texto)
        pintor.restore()

    def _pintar_guias(self, pintor: QPainter):
        """líneas que cruzan toda la pantalla por el borde que se está
        moviendo. un borde horizontal deja una línea horizontal, uno vertical
        una vertical y una esquina las dos, como los ejes de un editor de
        diseño, para medir y recortar de forma simétrica."""
        x, y = self._guia
        pintor.save()
        # un halo claro y fino da contraste sobre fondos oscuros sin engrosar
        # la línea, que va punteada y de un solo píxel
        for pluma in (QPen(QColor(255, 255, 255, 90), 2),
                      QPen(QColor(theme.accent()), 1, Qt.DashLine)):
            pintor.setPen(pluma)
            if x is not None:
                pintor.drawLine(QPointF(x, 0), QPointF(x, self.height()))
            if y is not None:
                pintor.drawLine(QPointF(0, y), QPointF(self.width(), y))
        pintor.restore()

    def _marco_lupa(self, cursor: QPointF) -> QRectF:
        """dónde va el recuadro de la lupa. se ubica en diagonal al cursor y
        salta de esquina si se saldría de la pantalla o si taparía la barra
        de herramientas, para no esconderse detrás de ella."""
        alto_total = _LUPA_LADO + _LUPA_ETIQUETA
        derecha = cursor.x() + _LUPA_MARGEN
        izquierda = cursor.x() - _LUPA_MARGEN - _LUPA_LADO
        abajo = cursor.y() + _LUPA_MARGEN
        arriba = cursor.y() - _LUPA_MARGEN - alto_total
        obstaculos = self._barra.geometrias_visibles() if self._barra.isVisible() else []
        candidatos = []
        for x, y in ((derecha, abajo), (izquierda, abajo), (derecha, arriba), (izquierda, arriba)):
            marco = QRectF(x, y, _LUPA_LADO, alto_total)
            cabe = (marco.left() >= 4 and marco.top() >= 4
                    and marco.right() <= self.width() - 4 and marco.bottom() <= self.height() - 4)
            libre = not any(marco.intersects(QRectF(o)) for o in obstaculos)
            candidatos.append((cabe, libre, marco))
        for cabe, libre, marco in candidatos:
            if cabe and libre:
                return marco
        for cabe, _, marco in candidatos:
            if cabe:
                return marco
        marco = candidatos[0][2]
        marco.moveTo(max(4, min(marco.x(), self.width() - _LUPA_LADO - 4)),
                     max(4, min(marco.y(), self.height() - alto_total - 4)))
        return marco

    def _pintar_lupa(self, pintor: QPainter, cursor: QPointF):
        """recuadro que amplía los píxeles bajo el cursor mientras se
        recorta, para acertar el borde exacto de la zona.

        toma un trozo pequeño de la captura alrededor del cursor a
        resolución física y lo agranda sin suavizar, así se ven los píxeles
        cuadrados. debajo van las coordenadas y el tamaño de la selección.
        """
        total = self._marco_lupa(cursor)
        marco = QRectF(total.x(), total.y(), _LUPA_LADO, _LUPA_LADO)

        # trozo físico centrado en el cursor
        cx, cy = cursor.x() * self._dpr, cursor.y() * self._dpr
        medio = _LUPA_MUESTRA * self._dpr / 2
        recorte = self.imagen.copy(QRectF(cx - medio, cy - medio, medio * 2, medio * 2).toRect())

        pintor.save()
        ruta = QPainterPath()
        ruta.addRoundedRect(marco, 8, 8)
        pintor.setClipPath(ruta)
        if not recorte.isNull():
            ampliada = recorte.scaled(_LUPA_LADO, _LUPA_LADO, Qt.KeepAspectRatioByExpanding,
                                      Qt.FastTransformation)
            pintor.drawImage(marco, ampliada)
        pintor.setClipping(False)

        # la cruz marca el píxel exacto que quedará en la esquina
        escala = _LUPA_LADO / _LUPA_MUESTRA
        centro = marco.center()
        pintor.setPen(QPen(QColor(theme.accent()), 1))
        pintor.drawLine(QPointF(marco.left(), centro.y()), QPointF(marco.right(), centro.y()))
        pintor.drawLine(QPointF(centro.x(), marco.top()), QPointF(centro.x(), marco.bottom()))
        # cuadrito resaltando el píxel central
        pintor.setBrush(Qt.NoBrush)
        pintor.setPen(QPen(QColor(255, 255, 255, 200), 1))
        pintor.drawRect(QRectF(centro.x() - escala / 2, centro.y() - escala / 2, escala, escala))

        pintor.setPen(QPen(QColor(theme.accent()), 1.4))
        pintor.drawRoundedRect(marco, 8, 8)

        # etiqueta con el tamaño de la selección, o con la coordenada física
        # bajo el cursor mientras todavía no hay selección
        etiqueta = QRectF(marco.x(), marco.bottom() + 2, _LUPA_LADO, 22)
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(QColor(0, 0, 0, 180))
        pintor.drawRoundedRect(etiqueta, 5, 5)
        pintor.setPen(QColor("#ffffff"))
        pintor.setFont(QFont("Segoe UI", 8))
        texto = f"{round(cx)}, {round(cy)}"
        if self._sel.isValid() and self._sel.width() > 0:
            texto = f"{round(self._sel.width() * self._dpr)} × {round(self._sel.height() * self._dpr)}"
        pintor.drawText(etiqueta, Qt.AlignCenter, texto)
        pintor.restore()

    def _pintar_pista(self, pintor: QPainter):
        """instrucción flotante arriba al centro mientras no hay selección."""
        texto = t("sel.hint")
        pintor.setFont(QFont("Segoe UI", 10))
        medidas = pintor.fontMetrics().boundingRect(texto).adjusted(-14, -8, 14, 8)
        chip = QRectF((self.width() - medidas.width()) / 2, 28, medidas.width(), medidas.height())
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(QColor(0, 0, 0, 170))
        pintor.drawRoundedRect(chip, 8, 8)
        pintor.setPen(QColor("#ffffff"))
        pintor.drawText(chip, Qt.AlignCenter, texto)

    def _grip_mover(self) -> QRectF:
        """el recuadro del agarre para mover el recorte, pegado a su esquina
        superior izquierda; si no cabe arriba, baja dentro."""
        lado = 26
        y = self._sel.top() - lado - 6
        if y < 4:
            y = self._sel.top() + 6
        return QRectF(self._sel.left(), y, lado, lado)

    def _pintar_grip(self, pintor: QPainter):
        g = self._grip_mover()
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(QColor(theme.accent()))
        pintor.drawRoundedRect(g, 6, 6)
        pix = icon("grip", "#ffffff", 16).pixmap(16, 16)
        pintor.drawPixmap(int(g.center().x() - 8), int(g.center().y() - 8), pix)
