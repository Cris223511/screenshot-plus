"""coordinador del modo presentación.

el panel lateral manda y la pantalla pausada obedece: la pausa se crea
cuando se activa una herramienta y se descarta al salir. además atiende los
atajos globales del panel y la ventanita de propiedades.
"""

from PySide6.QtCore import QObject, Signal
from PySide6.QtGui import QColor, QFont, QImage

from src.config.settings import settings
from src.ui.overlays import annotation_tools as an
from src.ui.overlays.discard_dialog import confirmar_descarte
from src.ui.overlays.floating_toolbar import FloatingToolbar
from src.ui.overlays.freeze_overlay import FreezeOverlay
from src.ui.overlays.properties_panel import PropertiesPanel


class _GlobalBridge(QObject):
    """trae los avisos del hilo de pynput al hilo de la interfaz."""
    tool = Signal(str)


class PresentationMode(QObject):
    """coordinador del modo: el panel manda, la pantalla pausada obedece.

    la pausa se crea recién cuando se activa una herramienta, con una foto
    fresca de ese momento; al despausar se descarta, así la próxima pausa
    muestra lo que de verdad esté en pantalla.
    """

    closed = Signal()
    copied = Signal(QImage)
    save_requested = Signal(QImage)

    def __init__(self):
        super().__init__()
        self.toolbar = FloatingToolbar()
        self.props = PropertiesPanel()
        self.overlay: FreezeOverlay | None = None

        b = self.toolbar
        b.mode_changed.connect(self._cambiar_modo)
        b.shape_changed.connect(self._cambiar_forma)
        b.active_reclicked.connect(self._alternar_props)
        b.undo_clicked.connect(lambda: self._con_overlay(lambda o: o.undo(), crear=False))
        b.redo_clicked.connect(lambda: self._con_overlay(lambda o: o.redo(), crear=False))
        b.clear_clicked.connect(lambda: self._con_overlay(lambda o: o.clear_drawings(), crear=False))
        b.capture_clicked.connect(lambda: self._con_overlay(lambda o: o.enter_capture()))
        b.image_clicked.connect(lambda: self._con_overlay(lambda o: o.insert_image()))
        b.exit_clicked.connect(self.close)
        b.moved.connect(lambda: self.props.place_near(self.toolbar))

        self.props.prop_changed.connect(self._aplicar_prop)
        self.props.minimized.connect(self._alternar_props)

        # atajos globales del panel: viven exactamente mientras el modo
        # presentación esté abierto (panel visible o minimizado al chip) y
        # van con alt más la letra de cada herramienta; con alt de por
        # medio no interfieren al escribir en otras aplicaciones
        self._listener_global = None
        self._puente_global = _GlobalBridge()
        self._puente_global.tool.connect(self._bind_herramienta)
        self._armar_listener_global()

        # el panel abre en reposo: ninguna herramienta activa hasta que el
        # usuario elija una
        self.toolbar.clear_mode()
        self.toolbar.fade_in()

    # ------------------------------------------------------------------ #
    # atajos globales del panel

    def _armar_listener_global(self):
        """registra alt+letra de cada herramienta en el motor de atajos.

        usa el mismo hook que los atajos de captura, así la tecla se la
        traga la app y no llega a la aplicación abierta, y el atajo
        responde aunque haya otras teclas sostenidas.
        """
        from src.ui.overlays.floating_toolbar import DEFAULT_KEYS, board_key
        from src.utils.hotkeys import motor, parsear
        enlaces = []
        for modo in DEFAULT_KEYS:
            letra = board_key(modo).lower()
            spec = parsear(f"alt+{letra}") if letra else None
            if spec:
                enlaces.append((spec[0], spec[1],
                                lambda m=modo: self._puente_global.tool.emit(m)))
        motor.poner_grupo("presentacion", enlaces)
        self._listener_global = True

    def _bind_herramienta(self, modo: str):
        # el modo presentación se calla ante un juego u otra app a pantalla
        # completa con prioridad; un navegador a pantalla completa no cuenta
        from src.core.capture import bloquea_presentacion
        if bloquea_presentacion():
            return
        self.toolbar.toggle_mode(modo)

    def _con_overlay(self, accion, crear: bool = True):
        """ejecuta una acción sobre la pantalla pausada.

        si no hay pausa y la acción la necesita (capturar), primero se
        activa el zoom; deshacer o limpiar sin pausa no hacen nada.
        """
        if self.overlay is None:
            if not crear:
                return
            self.toolbar.toggle_mode("zoom")
            if self.overlay is None:
                return
        accion(self.overlay)

    def _aplicar_prop(self, nombre: str, valor):
        """un cambio en la ventanita de propiedades ajusta el valor por
        defecto de la pizarra y, si hay selección, también los elementos
        seleccionados, en vivo."""
        o = self.overlay
        if o is None:
            return
        # con el láser activo, color y grosor editan al puntero mismo y
        # quedan guardados en las preferencias
        if self.toolbar.current_mode() == "laser":
            if nombre == "color":
                settings.set("laser_color", QColor(valor).name())
            elif nombre == "width":
                settings.set("laser_size", int(valor))
            o.update()
            return
        # con el pincel de ocultar activo, sus tres controles editan lo suyo
        # y no el trazo de dibujo; el grosor viaja como "width"
        pixel_activo = (self.toolbar.current_mode() == "pixelate"
                        or any(isinstance(i, an.PixelateItem) for i in o._seleccion))
        if nombre == "pixel_mode":
            o.pixel_modo = valor
            o.update()
            return
        if nombre == "pixel_amount":
            o.pixel_cantidad = int(valor)
            o.update()
            return
        if nombre == "width" and pixel_activo:
            o.pixel_grosor = int(valor)
            o.update()
            return
        if nombre == "color":
            o.color = QColor(valor)
        elif nombre == "width":
            o.ancho = float(valor)
        elif nombre == "dash":
            o.dash = valor
        elif nombre == "cap_start":
            o.cap_inicio = valor
        elif nombre == "cap_end":
            o.cap_fin = valor
        elif nombre == "opacity":
            o.opacidad = float(valor)
        elif nombre == "font_family":
            o.fuente.setFamily(valor)
        elif nombre == "font_size":
            o.fuente.setPointSize(int(valor))
        elif nombre == "bold":
            o.fuente.setBold(bool(valor))
        elif nombre == "italic":
            o.fuente.setItalic(bool(valor))
        elif nombre == "underline":
            o.fuente.setUnderline(bool(valor))
        elif nombre == "strike":
            o.fuente.setStrikeOut(bool(valor))
        elif nombre == "letter_spacing":
            o.fuente.setLetterSpacing(QFont.AbsoluteSpacing, float(valor))
        elif nombre == "rotation":
            o.texto_rotacion = float(valor)
        elif nombre == "text_bg":
            o.texto_bg = valor
        elif nombre == "text_bg_color":
            o.texto_bg_color = QColor(valor)
        elif nombre == "shadow":
            o.texto_sombra = bool(valor)
        elif nombre == "outline":
            o.texto_contorno = bool(valor)

        for item in o._seleccion:
            if nombre == "color" and not isinstance(item, an.ImageItem):
                item.color = QColor(valor)
            elif nombre == "width":
                item.width = float(valor)
            elif nombre == "dash":
                item.dash = valor
            elif nombre in ("cap_start", "cap_end") and isinstance(item, an.LineItem):
                setattr(item, nombre, valor)
            elif nombre == "opacity":
                item.opacity = float(valor)
            elif isinstance(item, an.TextItem):
                if nombre == "font_family":
                    item.font.setFamily(valor)
                elif nombre == "font_size":
                    item.font.setPointSize(int(valor))
                elif nombre == "bold":
                    item.font.setBold(bool(valor))
                elif nombre == "italic":
                    item.font.setItalic(bool(valor))
                elif nombre == "underline":
                    item.font.setUnderline(bool(valor))
                elif nombre == "strike":
                    item.font.setStrikeOut(bool(valor))
                elif nombre == "letter_spacing":
                    item.font.setLetterSpacing(QFont.AbsoluteSpacing, float(valor))
                elif nombre == "rotation":
                    item.rotation = float(valor)
                elif nombre == "text_bg":
                    item.bg = valor
                elif nombre == "text_bg_color":
                    item.bg_color = QColor(valor)
                elif nombre == "shadow":
                    item.shadow = bool(valor)
                elif nombre == "outline":
                    item.outline = bool(valor)
        o.update()

    def _cambiar_forma(self, forma: str):
        self._forma = forma
        if self.overlay is not None:
            self.overlay.forma = forma

    def _alternar_props(self):
        """re-clic sobre la herramienta activa: esconde o trae de vuelta la
        ventanita de propiedades; el estado se recuerda hasta cambiar de
        herramienta o seleccionar algo."""
        if self.props.isVisible():
            self._props_apagadas = True
            self.props.hide()
        else:
            self._props_apagadas = False
            self._actualizar_props()

    def _actualizar_props(self):
        """decide si la ventanita se ve y con qué contenido.

        regla simple y estable: visible con cualquier herramienta de
        dibujo o texto, y en selección solo cuando hay algo seleccionado
        (con los valores de ese algo cargados). el re-clic de la
        herramienta activa la alterna; seleccionar algo la trae siempre.
        """
        modo = self.toolbar.current_mode()
        o = self.overlay
        # con el panel recogido en el chip, las propiedades tampoco asoman
        if self.toolbar._minimizado:
            self.props.hide()
            return
        if o is not None and o._seleccion:
            self._props_apagadas = False
        if getattr(self, "_props_apagadas", False):
            self.props.hide()
            return
        con_props = (modo in ("brush", "highlight", "line", "arrow", "shape",
                              "text", "laser", "pixelate")
                     or (modo == "select" and o is not None and bool(o._seleccion)))
        if not con_props or o is None:
            self.props.hide()
            return
        if modo == "laser":
            self.props.load_defaults({"color": settings.get("laser_color", "#ff3b30"),
                                      "width": settings.get("laser_size", 14)})
        elif len(o._seleccion) != 1:
            # el grosor visible es el del pincel de ocultar cuando esa
            # herramienta manda, si no el del trazo de dibujo
            grosor = o.pixel_grosor if modo == "pixelate" else o.ancho
            self.props.load_defaults({"color": o.color.name(), "width": grosor,
                                      "dash": o.dash, "cap_start": o.cap_inicio,
                                      "cap_end": o.cap_fin, "opacity": o.opacidad,
                                      "font": o.fuente, "pixel_mode": o.pixel_modo,
                                      "pixel_amount": o.pixel_cantidad})
        self.props.show_for(modo, o._seleccion)
        self.props.place_near(self.toolbar)
        if not self.props.isVisible():
            self.props.fade_in()

    def _confirmar_descarte(self) -> bool:
        """antes de despausar con dibujos hechos, se pregunta. la casilla de
        no volver a mostrar apaga la advertencia, que se reactiva en
        opciones, pestaña presentación."""
        o = self.overlay
        return o is None or confirmar_descarte(bool(o._items))

    def _cambiar_modo(self, modo: str):
        # cambiar de herramienta limpia el escondido manual de propiedades
        self._props_apagadas = False
        if modo == "none":
            if not self._confirmar_descarte():
                # el usuario se arrepintió: el botón de la herramienta
                # vuelve a marcarse y la pausa sigue tal cual
                if self.overlay is not None:
                    self.toolbar.set_checked_silent(self.overlay.mode)
                return
            self._despausar()
            return
        if self.overlay is None:
            # los paneles están excluidos de la captura a nivel de
            # windows, así que la foto congelada sale limpia sin tener
            # que esconder nada: cero parpadeos
            # con la pantalla pausada el teclado queda enjaulado: ni la tecla
            # windows ni alt+tab sacan al usuario de lo que está dibujando
            from src.utils.hotkeys import motor
            self._guardia = motor.bloquear()
            self.overlay = FreezeOverlay()
            self.overlay.forma = getattr(self, "_forma", "rect")
            self.overlay.escape_pressed.connect(self._escape)
            self.overlay.mode_key_pressed.connect(self.toolbar.toggle_mode)
            self.overlay.selection_changed.connect(self._actualizar_props)
            self.overlay.item_reclicked.connect(self._alternar_props)
            self.overlay.window_activated.connect(self._subir_paneles)
            self.overlay.copied.connect(self.copied)
            self.overlay.save_requested.connect(self.save_requested)
            self.overlay.show()
        self.overlay.set_mode(modo)
        self.overlay.activateWindow()
        self.overlay.setFocus()
        self._actualizar_props()
        self._subir_paneles()

    def _subir_paneles(self):
        """los flotantes siempre por encima de la pantalla pausada.

        se llama en cada activación de la pausa: sin esto, el primer clic
        para dibujar subía el overlay y dejaba tapados el panel, las
        propiedades y hasta el chip de restaurar. con el panel minimizado
        solo se sube el chip; nunca se resucita el panel ni las propiedades.
        """
        if self.toolbar._minimizado:
            chip = self.toolbar._chip
            if chip is not None and chip.isVisible():
                chip.raise_()
            return
        self.toolbar.raise_()
        if self.props.isVisible():
            self.props.raise_()

    def _despausar(self):
        self.props.hide()
        guardia = getattr(self, "_guardia", None)
        if guardia is not None:
            guardia.soltar()
            self._guardia = None
        if self.overlay is not None:
            overlay = self.overlay
            self.overlay = None
            overlay.close()

    def _escape(self):
        if not self._confirmar_descarte():
            return
        self.toolbar.clear_mode()
        self._despausar()

    def close(self):
        if not self._confirmar_descarte():
            return
        if self._listener_global is not None:
            from src.utils.hotkeys import motor
            motor.quitar_grupo("presentacion")
            self._listener_global = None
        self._despausar()
        self.props.close()
        self.toolbar.close()
        self.closed.emit()
