"""barra de herramientas de los editores de anotaciones.

la usan el editor de la captura de región (donde flota bajo la selección) y
el editor de ventana de la captura con desplazamiento (donde va embebida).
tiene dos zonas: la fila de herramientas y acciones, y la de opciones, que
muestra únicamente lo que aplica a la herramienta activa o al elemento
tomado. cuando hay elementos tomados, los controles cargan sus valores
reales para editarlos en vivo.
"""

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QColor, QFont
from PySide6.QtWidgets import (QBoxLayout, QComboBox, QFrame, QHBoxLayout,
                               QLabel, QSlider, QSpinBox, QVBoxLayout, QWidget)

from src.i18n.translator import t
from src.ui.overlays import annotation_tools as an
from src.ui.overlays.properties_panel import system_fonts
from src.ui.themes.theme_manager import theme
from src.ui.widgets.animated_button import AnimatedButton
from src.ui.widgets.color_palette import ColorPalette
from src.ui.widgets.icons import icon

# herramienta con la que arranca cada editor: las formas, con el rectángulo
# listo para dibujar apenas se termina de elegir la zona
HERRAMIENTA_INICIAL = "shape"

# herramientas de la fila principal, en orden: nombre, ícono y texto de ayuda
_HERRAMIENTAS = (("select", "select", "tool.select"), ("shape", "shape-rect", "tool.shapes"),
                 ("line", "line", "tool.line"), ("arrow", "arrow", "tool.arrow"),
                 ("brush", "brush", "tool.brush"), ("text", "text", "tool.text"),
                 ("pixelate", "pixelate", "tool.pixelate"), ("eraser", "eraser", "tool.eraser"))

# claves de traducción del nombre de cada forma del catálogo
_NOMBRES_FORMA = {"rect": "tool.rect", "rounded": "tool.rounded", "ellipse": "tool.ellipse",
                  "triangle": "tool.triangle", "diamond": "tool.diamond",
                  "pentagon": "tool.pentagon", "hexagon": "tool.hexagon", "star": "tool.star"}


class AnnotationToolbar(QWidget):
    tool_changed = Signal(str)
    shape_changed = Signal(str)
    color_changed = Signal(QColor)
    width_changed = Signal(int)
    dash_changed = Signal(str)
    cap_start_changed = Signal(str)
    cap_end_changed = Signal(str)
    opacity_changed = Signal(float)
    font_changed = Signal(str)
    font_size_changed = Signal(int)
    bold_toggled = Signal(bool)
    italic_toggled = Signal(bool)
    pixel_mode_changed = Signal(str)
    pixel_amount_changed = Signal(int)
    pixel_size_changed = Signal(int)
    eraser_size_changed = Signal(int)
    layout_changed = Signal()
    undo_clicked = Signal()
    redo_clicked = Signal()
    clear_clicked = Signal()
    copy_clicked = Signal()
    save_clicked = Signal()
    cancel_clicked = Signal()

    def __init__(self, parent=None, opciones_flotantes=False):
        super().__init__(parent)
        self.setObjectName("barraFlotante")
        self.setAttribute(Qt.WA_StyledBackground, True)
        # sobre la barra el mouse es una flecha normal, no la cruz del
        # overlay que tiene debajo
        self.setCursor(Qt.ArrowCursor)
        # en el overlay de captura las opciones y las figuras flotan aparte
        # para no estirar las herramientas; en el editor de ventana van
        # embebidas como filas de la propia barra
        self._opciones_flotantes = opciones_flotantes

        self._columna = QVBoxLayout(self)
        self._columna.setContentsMargins(8, 6, 8, 6)
        self._columna.setSpacing(4)
        self._fila = QHBoxLayout()
        self._fila.setSpacing(2)
        self._columna.addLayout(self._fila)
        self._separadores: list[QFrame] = []
        self._vertical = False
        self._botones: dict[str, AnimatedButton] = {}
        self._herramienta = HERRAMIENTA_INICIAL

        self._armar_fila_principal()
        self._armar_contextual()
        self._armar_selector_formas()
        self.activate(HERRAMIENTA_INICIAL)

    # ------------------------------------------------------------------ #
    # construcción

    def _boton(self, nombre_icono: str, tooltip: str, marcable: bool = False) -> AnimatedButton:
        b = AnimatedButton()
        b.setIcon(icon(nombre_icono, theme.icon_color()))
        b.setIconSize(QSize(20, 20))
        b.setToolTip(tooltip)
        b.setCheckable(marcable)
        b.setCursor(Qt.PointingHandCursor)
        return b

    def _separador(self):
        linea = QFrame()
        linea.setFrameShape(QFrame.VLine)
        linea.setStyleSheet("color: rgba(128,128,128,60);")
        self._fila.addWidget(linea)
        self._separadores.append(linea)

    def _armar_fila_principal(self):
        for nombre, nombre_icono, clave in _HERRAMIENTAS:
            b = self._boton(nombre_icono, t(clave), True)
            self._fila.addWidget(b)
            self._botones[nombre] = b
            if nombre == "shape":
                # el clic en las figuras activa la herramienta y, si ya
                # estaba activa, abre o cierra la barrita de figuras
                b.clicked.connect(self._pulsar_formas)
            else:
                b.clicked.connect(lambda _=False, n=nombre: self.activate(n))
        self._separador()
        for nombre_icono, texto, senal in (("undo", t("tool.undo") + "  (Ctrl+Z)", self.undo_clicked),
                                           ("redo", t("tool.redo") + "  (Ctrl+Y)", self.redo_clicked),
                                           ("clear", t("tool.clear"), self.clear_clicked)):
            b = self._boton(nombre_icono, texto)
            b.clicked.connect(senal)
            self._fila.addWidget(b)
        self._separador()
        for nombre_icono, texto, senal in (("copy", t("tool.copy") + "  (Ctrl+C)", self.copy_clicked),
                                           ("save", t("tool.save") + "  (Ctrl+S)", self.save_clicked),
                                           ("close", t("tool.cancel") + "  (Esc)", self.cancel_clicked)):
            b = self._boton(nombre_icono, texto)
            b.clicked.connect(senal)
            self._fila.addWidget(b)
        # espaciador al final para que, con la barra embebida y a lo ancho,
        # los botones queden juntos a la izquierda en lugar de repartirse
        self._fila.addStretch()

    def _panel_secundario(self, margenes: tuple, espaciado: int,
                          posicion: int) -> tuple[QWidget, QHBoxLayout]:
        """contenedor de una barrita secundaria (figuras u opciones). flotante
        es hija del overlay y se ubica aparte; embebida es una fila más de la
        barra, en la posición indicada."""
        if self._opciones_flotantes:
            panel = QWidget(self.parent())
            panel.setObjectName("barraFlotante")
            panel.setAttribute(Qt.WA_StyledBackground, True)
            panel.setCursor(Qt.ArrowCursor)
        else:
            panel = QWidget()
            self._columna.insertWidget(posicion, panel)
        panel.hide()
        fila = QHBoxLayout(panel)
        fila.setContentsMargins(*margenes)
        fila.setSpacing(espaciado)
        return panel, fila

    def _armar_selector_formas(self):
        """barrita con las figuras disponibles, aparte de la de herramientas.
        se abre con un segundo clic sobre la herramienta de figuras y se
        cierra al elegir una."""
        # las figuras van entre la fila de herramientas y la de opciones
        self._selector, fila = self._panel_secundario((8, 6, 8, 6), 2, 1)
        for clave, (nombre_icono, _clase) in an.SHAPES.items():
            b = self._boton(nombre_icono, t(_NOMBRES_FORMA[clave]))
            b.clicked.connect(lambda _=False, c=clave, i=nombre_icono: self._elegir_forma(c, i))
            fila.addWidget(b)

    def _deslizador(self, texto: str | None, minimo: int, maximo: int, valor: int,
                    ancho: int) -> tuple[QLabel | None, QSlider]:
        """deslizador de las opciones, con su rótulo opcional delante."""
        rotulo = None
        if texto is not None:
            rotulo = QLabel(texto)
            rotulo.setObjectName("secundario")
            self._ctx.addWidget(rotulo)
        deslizador = QSlider(Qt.Horizontal)
        deslizador.setRange(minimo, maximo)
        deslizador.setValue(valor)
        deslizador.setFixedWidth(ancho)
        self._ctx.addWidget(deslizador)
        return rotulo, deslizador

    def _armar_contextual(self):
        self._hay_opciones = False
        margenes = (8, 6, 8, 6) if self._opciones_flotantes else (2, 0, 2, 0)
        self._contextual, self._ctx = self._panel_secundario(margenes, 8, 1)
        ctx = self._ctx

        self._paleta = ColorPalette()
        self._paleta.color_selected.connect(self.color_changed)
        ctx.addWidget(self._paleta)

        self._rotulo_grosor, self._grosor = self._deslizador(t("tool.thickness"), 1, 24, 3, 80)
        self._grosor.valueChanged.connect(self.width_changed)

        # todos los estilos de trazo del modelo, en el mismo orden
        self._trazo = QComboBox()
        for clave in an.DASHES:
            self._trazo.addItem(t(f"tool.dash_{clave}"), clave)
        self._trazo.currentIndexChanged.connect(
            lambda i: self.dash_changed.emit(self._trazo.itemData(i)))
        ctx.addWidget(self._trazo)

        # remates de inicio y de final para líneas y flechas
        self._cap_inicio = QComboBox()
        self._cap_fin = QComboBox()
        for clave in an.CAPS:
            self._cap_inicio.addItem(f'{t("tool.line_start")}: {t(f"tool.cap_{clave}")}', clave)
            self._cap_fin.addItem(f'{t("tool.line_end")}: {t(f"tool.cap_{clave}")}', clave)
        self._cap_inicio.currentIndexChanged.connect(
            lambda i: self.cap_start_changed.emit(self._cap_inicio.itemData(i)))
        self._cap_fin.currentIndexChanged.connect(
            lambda i: self.cap_end_changed.emit(self._cap_fin.itemData(i)))
        ctx.addWidget(self._cap_inicio)
        ctx.addWidget(self._cap_fin)

        # la lista de tipografías es lo más caro de armar (en un arranque en
        # frío el sistema tarda segundos en enumerarlas), así que el
        # desplegable nace con una sola entrada y se llena la primera vez
        # que de verdad hace falta
        self._fuente = QComboBox()
        self._fuente.setFixedWidth(160)
        self._fuentes_cargadas = False
        self._fuente.addItem("Segoe UI")
        self._fuente.currentTextChanged.connect(self.font_changed)
        ctx.addWidget(self._fuente)

        self._tamano = QSpinBox()
        self._tamano.setRange(8, 96)
        self._tamano.setValue(18)
        self._tamano.setToolTip(t("tool.fontsize"))
        self._tamano.valueChanged.connect(self.font_size_changed)
        ctx.addWidget(self._tamano)

        self._rotulo_opacidad, self._opacidad = self._deslizador(t("tool.opacity"), 10, 100, 100, 70)
        self._opacidad.valueChanged.connect(lambda v: self.opacity_changed.emit(v / 100.0))

        self._negrita = self._boton_estilo("bold", t("tool.bold"), self.bold_toggled)
        self._cursiva = self._boton_estilo("italic", t("tool.italic"), self.italic_toggled)

        # controles del pincel de ocultar: efecto, intensidad y grosor. sus
        # valores por defecto no se guardan, arrancan siempre igual
        self._pixel_modo = QComboBox()
        self._pixel_modo.addItem(t("pixel.pixelate"), "pixelate")
        self._pixel_modo.addItem(t("pixel.blur"), "blur")
        self._pixel_modo.setCurrentIndex(max(0, self._pixel_modo.findData(an.PIXEL_MODO)))
        self._pixel_modo.currentIndexChanged.connect(
            lambda i: self.pixel_mode_changed.emit(self._pixel_modo.itemData(i)))
        ctx.addWidget(self._pixel_modo)
        self._rotulo_pixel, self._pixel_cantidad = self._deslizador(
            t("pixel.amount"), 2, 40, an.PIXEL_CANTIDAD, 70)
        self._pixel_cantidad.valueChanged.connect(self.pixel_amount_changed)
        self._rotulo_pixel_g, self._pixel_grosor = self._deslizador(
            t("pixel.brush"), 6, 120, an.PIXEL_GROSOR, 70)
        self._pixel_grosor.valueChanged.connect(self.pixel_size_changed)

        # el borrador solo tiene grosor: el tamaño del área que limpia
        self._rotulo_borrador, self._borrador_grosor = self._deslizador(
            t("tool.thickness"), 6, 120, an.BORRADOR_GROSOR, 70)
        self._borrador_grosor.valueChanged.connect(self.eraser_size_changed)

        ctx.addStretch()

    def _boton_estilo(self, nombre_icono: str, tooltip: str, senal) -> AnimatedButton:
        b = AnimatedButton()
        b.setIcon(icon(nombre_icono, theme.icon_color()))
        b.setCheckable(True)
        b.setToolTip(tooltip)
        b.toggled.connect(senal)
        self._ctx.addWidget(b)
        return b

    # ------------------------------------------------------------------ #
    # figuras

    def _mostrar_selector(self, visible: bool):
        self._selector.setVisible(visible)
        self._selector.adjustSize()
        self.adjustSize()
        self.layout_changed.emit()

    def selector_visible(self) -> bool:
        return self._selector.isVisible()

    def _pulsar_formas(self):
        """clic en la herramienta de figuras.

        si venía de otra herramienta, queda activa con la última figura
        elegida y lista para dibujar, sin abrir nada más. si ya estaba
        activa, el clic abre o cierra la barrita con todas las figuras.
        """
        if self._herramienta == "shape":
            # un botón marcable se desmarca solo al pulsarlo; se corrige
            self._botones["shape"].setChecked(True)
            self._mostrar_selector(not self._selector.isVisible())
        else:
            self.activate("shape")

    def _elegir_forma(self, clave: str, nombre_icono: str):
        self._botones["shape"].setIcon(icon(nombre_icono, theme.icon_color()))
        self.activate("shape")
        self.shape_changed.emit(clave)
        # elegida la figura, la barrita se cierra y ya se puede dibujar
        self._mostrar_selector(False)

    def activar_por_atajo(self, nombre: str):
        """las letras de herramienta se comportan igual que el clic."""
        if nombre == "shape":
            self._pulsar_formas()
        else:
            self.activate(nombre)

    # ------------------------------------------------------------------ #
    # estado

    def _asegurar_fuentes(self):
        """llena el desplegable de tipografías la primera vez que se necesita.

        se bloquean las señales mientras se arma, porque agregar el primer
        elemento cambiaría la tipografía en uso sin que nadie la haya elegido.
        """
        if self._fuentes_cargadas:
            return
        self._fuentes_cargadas = True
        actual = self._fuente.currentText() or "Segoe UI"
        self._fuente.blockSignals(True)
        self._fuente.clear()
        for familia in system_fonts():
            self._fuente.addItem(familia)
            self._fuente.setItemData(self._fuente.count() - 1, QFont(familia), Qt.FontRole)
        if self._fuente.count() == 0:
            self._fuente.addItem(actual)
        indice = self._fuente.findText(actual)
        if indice < 0:
            indice = self._fuente.findText("Segoe UI")
        if indice >= 0:
            self._fuente.setCurrentIndex(indice)
        self._fuente.blockSignals(False)

    @property
    def herramienta(self) -> str:
        return self._herramienta

    @property
    def hay_opciones(self) -> bool:
        """si la herramienta o el elemento tomado tienen opciones que mostrar."""
        return self._hay_opciones

    @property
    def panel_opciones(self) -> QWidget:
        return self._contextual

    @property
    def panel_figuras(self) -> QWidget:
        return self._selector

    def geometrias_visibles(self) -> list:
        """lo que ocupan la barra y sus barritas, para que nada se pinte debajo."""
        return [w.geometry() for w in (self, self._contextual, self._selector) if w.isVisible()]

    def activate(self, nombre: str):
        self._herramienta = nombre
        for n, b in self._botones.items():
            b.setChecked(n == nombre)
        if nombre != "shape" and self._selector.isVisible():
            self._selector.hide()
        self.tool_changed.emit(nombre)
        self.configure(nombre)

    def clear_tools(self):
        """desmarca todos los botones de herramienta, sin emitir nada. lo usa
        el editor de ventana cuando activa la mano o el recorte, que no son
        botones de esta barra, para que ninguna quede marcada a la vez."""
        for b in self._botones.values():
            b.setChecked(False)

    def _controles_de_valores(self) -> tuple:
        return (self._grosor, self._trazo, self._cap_inicio, self._cap_fin, self._fuente,
                self._tamano, self._negrita, self._cursiva, self._opacidad)

    def configure(self, tipo: str, item: an.Item | None = None):
        """decide qué controles se ven y con qué valores.

        sin item, los controles muestran los valores por defecto de la
        herramienta; con item, cargan los del elemento para editarlo. las
        señales se silencian durante la carga, si no cada setValue
        dispararía un cambio fantasma sobre el propio elemento.
        """
        es_forma = tipo == "shape"
        es_lineal = tipo in ("line", "arrow")
        es_trazo = es_forma or es_lineal or tipo == "brush"
        es_texto = tipo == "text"
        es_pixel = tipo == "pixelate"
        es_borrador = tipo == "eraser"
        es_imagen = isinstance(item, an.ImageItem)

        if es_texto or isinstance(item, an.TextItem):
            self._asegurar_fuentes()
        # quien aloja la barra muestra y ubica la ventanita de opciones; aquí
        # solo se anota si hay algo que ofrecer para la herramienta actual
        self._hay_opciones = es_trazo or es_texto or es_pixel or es_borrador or es_imagen
        for w in (self._rotulo_borrador, self._borrador_grosor):
            w.setVisible(es_borrador)
        self._paleta.setVisible((es_trazo or es_texto) and not es_imagen)
        for w in (self._rotulo_grosor, self._grosor):
            w.setVisible(es_trazo and not es_imagen)
        for w in (self._rotulo_opacidad, self._opacidad):
            w.setVisible(es_trazo or es_texto or es_imagen)
        self._trazo.setVisible((es_forma or es_lineal) and not es_imagen)
        self._cap_inicio.setVisible(es_lineal)
        self._cap_fin.setVisible(es_lineal)
        for w in (self._fuente, self._tamano, self._negrita, self._cursiva):
            w.setVisible(es_texto)
        for w in (self._pixel_modo, self._rotulo_pixel, self._pixel_cantidad,
                  self._rotulo_pixel_g, self._pixel_grosor):
            w.setVisible(es_pixel)

        if isinstance(item, an.PixelateItem):
            controles = (self._pixel_modo, self._pixel_cantidad, self._pixel_grosor)
            for control in controles:
                control.blockSignals(True)
            self._pixel_modo.setCurrentIndex(max(0, self._pixel_modo.findData(item.mode)))
            self._pixel_cantidad.setValue(int(item.amount))
            self._pixel_grosor.setValue(int(item.width))
            for control in controles:
                control.blockSignals(False)

        if item is not None:
            for control in self._controles_de_valores():
                control.blockSignals(True)
            self._opacidad.setValue(int(item.opacity * 100))
            self._grosor.setValue(int(item.width))
            self._trazo.setCurrentIndex(max(0, self._trazo.findData(item.dash)))
            if isinstance(item, an.LineItem):
                self._cap_inicio.setCurrentIndex(max(0, self._cap_inicio.findData(item.cap_start)))
                self._cap_fin.setCurrentIndex(max(0, self._cap_fin.findData(item.cap_end)))
            if isinstance(item, an.TextItem):
                indice = self._fuente.findText(item.font.family())
                if indice >= 0:
                    self._fuente.setCurrentIndex(indice)
                self._tamano.setValue(item.font.pointSize())
                self._negrita.setChecked(item.font.bold())
                self._cursiva.setChecked(item.font.italic())
            for control in self._controles_de_valores():
                control.blockSignals(False)

        self._sincronizar_contextual()

    def configure_multi(self, items: list):
        """con varios elementos tomados se muestran solo las opciones que
        aplican a todos a la vez, así se editan en conjunto sin ofrecer algo
        que a alguno no le sirve."""
        def comun(propiedad: str) -> bool:
            return all(an.admite(i, propiedad) for i in items)

        color, grosor, opacidad = comun("color"), comun("grosor"), comun("opacidad")
        dash, caps, texto = comun("dash"), comun("caps"), comun("texto")

        if texto:
            self._asegurar_fuentes()
        self._hay_opciones = color or grosor or opacidad or dash or caps or texto
        self._paleta.setVisible(color)
        for w in (self._rotulo_grosor, self._grosor):
            w.setVisible(grosor)
        for w in (self._rotulo_opacidad, self._opacidad):
            w.setVisible(opacidad)
        self._trazo.setVisible(dash)
        self._cap_inicio.setVisible(caps)
        self._cap_fin.setVisible(caps)
        for w in (self._fuente, self._tamano, self._negrita, self._cursiva):
            w.setVisible(texto)
        # ni el ocultar ni el borrador tienen sentido en conjunto
        for w in (self._pixel_modo, self._rotulo_pixel, self._pixel_cantidad,
                  self._rotulo_pixel_g, self._pixel_grosor,
                  self._rotulo_borrador, self._borrador_grosor):
            w.setVisible(False)
        self._sincronizar_contextual()

    def _sincronizar_contextual(self):
        # embebida, la barra decide sola si la fila de opciones se ve;
        # flotante, es el overlay quien la muestra y ubica
        if not self._opciones_flotantes:
            self._contextual.setVisible(self._hay_opciones)
        self.adjustSize()
        self._contextual.adjustSize()
        self.layout_changed.emit()

    def orientar(self, vertical: bool):
        """cambia la barra entre horizontal y en columna al costado.

        cuando la selección llega abajo del monitor y no cabe ni arriba ni
        debajo, la barra se planta vertical a un lado, con las mismas
        herramientas y controles, solo que apilados.
        """
        if vertical == self._vertical:
            return
        self._vertical = vertical
        direccion = QBoxLayout.TopToBottom if vertical else QBoxLayout.LeftToRight
        self._fila.setDirection(direccion)
        self._ctx.setDirection(direccion)
        for linea in self._separadores:
            linea.setFrameShape(QFrame.HLine if vertical else QFrame.VLine)
        # apilados, los deslizadores se ven mejor con ancho fijo; en fila
        # vuelven a su medida natural
        for w in (self._grosor, self._pixel_cantidad, self._pixel_grosor, self._opacidad):
            w.setFixedWidth(120 if vertical else 70)
        self._ctx.setSpacing(4 if vertical else 8)
        self.adjustSize()
        self._contextual.adjustSize()
        self.layout_changed.emit()
