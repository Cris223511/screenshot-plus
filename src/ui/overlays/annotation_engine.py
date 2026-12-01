"""motor de anotación compartido por los editores de imagen.

el editor de la captura de región y el editor de ventana de la captura con
desplazamiento dibujan, seleccionan, mueven, estiran, deshacen y editan
texto exactamente igual. lo único que cambia entre ellos es dónde se puede
dibujar (la zona elegida o toda la imagen), si la vista tiene zoom y de qué
manera se avisa a la barra de herramientas. esas diferencias entran por
cuatro métodos que cada editor redefine; el resto vive en este archivo una sola vez.

es un mixin pensado para mezclarse con un QWidget: usa su update(), su
setCursor() y su geometría.
"""

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QGuiApplication, QImage, QPainterPath, QPen
from PySide6.QtWidgets import QLineEdit

from src.i18n.translator import t
from src.ui.overlays import annotation_tools as an

# herramientas que siguen activas al terminar de dibujar con ellas. el resto
# deja lo recién dibujado seleccionado y pasa a la herramienta de selección
_HERRAMIENTAS_CONTINUAS = ("brush", "pixelate", "shape")

# cursor de cada herramienta; las que no están usan la cruz de dibujo
_CURSORES_HERRAMIENTA = {"select": Qt.ArrowCursor, "text": Qt.IBeamCursor}


class MotorAnotacion:
    # ------------------------------------------------------------------ #
    # lo que cada editor define

    def _zona_dibujo(self) -> QRectF | None:
        """el área donde se puede dibujar; None significa toda la imagen."""
        return None

    def _zoom_vista(self) -> float:
        """cuántas veces está ampliada la vista (1.0 es tamaño real)."""
        return 1.0

    def _pedir_herramienta(self, nombre: str):
        """pide a la barra que active una herramienta."""
        raise NotImplementedError

    def _seleccion_cambio(self):
        """avisa que cambió lo seleccionado, para refrescar la barra."""

    def _zona_pegado(self) -> QRectF:
        """el área en cuyo centro entra una imagen pegada."""
        raise NotImplementedError

    # ------------------------------------------------------------------ #
    # estado

    def _iniciar_motor(self, imagen: QImage, dpr: float):
        self.imagen = imagen
        self._dpr = dpr
        self.items: list[an.Item] = []
        self.rehechos: list[an.Item] = []
        self.seleccion: list[an.Item] = []        # elementos tomados (uno o varios)
        self._banda: QRectF | None = None          # recuadro elástico de selección
        self._arrastre: dict | None = None

        # valores por defecto de cada herramienta nueva. los del ocultar y el
        # borrador no se guardan a disco: arrancan igual en cada sesión
        self.tool = "shape"
        self.forma = "rect"
        self.color = QColor("#e5484d")
        self.ancho = 3
        self.dash = "solid"
        self.cap_inicio = "none"
        self.cap_fin = "arrow_filled"
        self.opacidad = 1.0
        self.fuente = QFont("Segoe UI", 18)
        self.pixel_modo = an.PIXEL_MODO
        self.pixel_cantidad = an.PIXEL_CANTIDAD
        self.pixel_grosor = an.PIXEL_GROSOR
        self.borrador_grosor = an.BORRADOR_GROSOR
        self.cursor_pincel: QPointF | None = None  # círculo de tamaño del pincel

        self._editor: QLineEdit | None = None
        self._editor_pos = QPointF()

    @property
    def activo(self) -> an.Item | None:
        """el elemento único, cuando hay exactamente uno tomado; sirve para
        lo que solo aplica de a uno, como estirar por los tiradores."""
        return self.seleccion[0] if len(self.seleccion) == 1 else None

    @property
    def editando_texto(self) -> bool:
        return self._editor is not None

    def _en_zona(self, punto: QPointF) -> bool:
        zona = self._zona_dibujo()
        return zona is None or zona.contains(punto)

    def cambiar_herramienta(self, nombre: str):
        self.commit_texto()
        self.tool = nombre
        if nombre != "select":
            self.seleccion = []
        if nombre not in ("pixelate", "eraser"):
            # solo el ocultar y el borrador muestran el círculo de tamaño; el
            # pincel normal pinta y ya, sin nada alrededor
            self.cursor_pincel = None
        self.aplicar_cursor_herramienta()
        self.update()

    def aplicar_cursor_herramienta(self):
        self.setCursor(_CURSORES_HERRAMIENTA.get(self.tool, Qt.CrossCursor))

    # ------------------------------------------------------------------ #
    # propiedades: cada cambio afecta a lo seleccionado, si lo hay, y de
    # paso queda como valor por defecto para el próximo dibujo

    def _a_seleccion(self, propiedad: str, cambiar):
        """aplica un cambio a lo seleccionado que admita la propiedad."""
        tocados = [it for it in self.seleccion if an.admite(it, propiedad)]
        for it in tocados:
            cambiar(it)
        if tocados:
            self.update()

    def aplicar_color(self, color: QColor):
        self.color = QColor(color)
        self._a_seleccion("color", lambda it: setattr(it, "color", QColor(color)))

    def aplicar_grosor(self, valor: int):
        self.ancho = valor
        self._a_seleccion("grosor", lambda it: setattr(it, "width", valor))

    def aplicar_dash(self, dash: str):
        self.dash = dash
        self._a_seleccion("dash", lambda it: setattr(it, "dash", dash))

    def aplicar_cap(self, extremo: str, remate: str):
        """extremo es "cap_start" o "cap_end", el atributo del elemento."""
        if extremo == "cap_start":
            self.cap_inicio = remate
        else:
            self.cap_fin = remate
        self._a_seleccion("caps", lambda it: setattr(it, extremo, remate))

    def aplicar_opacidad(self, valor: float):
        self.opacidad = valor
        self._a_seleccion("opacidad", lambda it: setattr(it, "opacity", valor))

    def aplicar_fuente(self, familia: str):
        self.fuente.setFamily(familia)
        self._a_seleccion("texto", lambda it: it.font.setFamily(familia))

    def aplicar_tamano(self, puntos: int):
        self.fuente.setPointSize(puntos)
        self._a_seleccion("texto", lambda it: it.font.setPointSize(puntos))

    def aplicar_estilo_fuente(self, metodo: str, valor: bool):
        """metodo es setBold o setItalic, de QFont."""
        getattr(self.fuente, metodo)(valor)
        self._a_seleccion("texto", lambda it: getattr(it.font, metodo)(valor))

    def aplicar_pixel(self, campo: str, valor):
        """campo es mode, amount o size. las opciones del ocultar quedan como
        valor por defecto de la sesión y, si hay un trazo tomado, se reajusta
        en vivo."""
        if campo == "mode":
            self.pixel_modo = valor
        elif campo == "amount":
            self.pixel_cantidad = int(valor)
        elif campo == "size":
            self.pixel_grosor = int(valor)
        for it in self.seleccion:
            if isinstance(it, an.PixelateItem):
                if campo == "mode":
                    it.mode = valor
                elif campo == "amount":
                    it.amount = int(valor)
                else:
                    it.width = int(valor)
                self.update()

    def aplicar_borrador(self, valor: int):
        self.borrador_grosor = int(valor)
        self.update()

    # ------------------------------------------------------------------ #
    # acciones sobre la lista de elementos

    def agregar(self, item: an.Item):
        """suma un elemento. dibujar algo nuevo invalida la rama de rehechos,
        como en cualquier editor."""
        self.items.append(item)
        self.rehechos.clear()

    def deshacer(self):
        self.commit_texto()
        if self.items:
            quitado = self.items.pop()
            self.rehechos.append(quitado)
            if quitado in self.seleccion:
                self.seleccion.remove(quitado)
            self.update()

    def rehacer(self):
        if self.rehechos:
            self.items.append(self.rehechos.pop())
            self.update()

    def limpiar(self):
        self.commit_texto()
        self.items.clear()
        self.seleccion = []
        self.update()

    def borrar_seleccion(self):
        """suprimir borra todo lo que esté tomado, sea uno o varios."""
        for it in self.seleccion:
            if it in self.items:
                self.items.remove(it)
        self.seleccion = []
        self._seleccion_cambio()
        self.update()

    def pegar_imagen(self):
        """ctrl+v suma la imagen del portapapeles como un elemento más, al
        60 por ciento del área como máximo y centrada en ella."""
        imagen = QGuiApplication.clipboard().image()
        zona = self._zona_pegado()
        if imagen.isNull() or not zona.isValid():
            return
        factor = min(1.0, zona.width() * 0.6 / max(1, imagen.width()),
                     zona.height() * 0.6 / max(1, imagen.height()))
        ancho, alto = imagen.width() * factor, imagen.height() * factor
        centro = zona.center()
        nuevo = an.ImageItem(QRectF(centro.x() - ancho / 2, centro.y() - alto / 2, ancho, alto), imagen)
        nuevo.opacity = self.opacidad
        self.agregar(nuevo)
        self.seleccion = [nuevo]
        self._pedir_herramienta("select")
        self._seleccion_cambio()
        self.update()

    def _borrar_en(self, punto: QPointF):
        """el borrador quita cualquier anotación que su círculo toque, del
        tamaño que marque su grosor."""
        circulo = QPainterPath()
        radio = max(2.0, self.borrador_grosor / 2)
        circulo.addEllipse(punto, radio, radio)
        borrado = False
        for item in reversed(list(self.items)):
            trazo = an.trazo_ancho(item.path(), max(1.0, item.width))
            if trazo.intersects(circulo) or item.contains(punto):
                self.items.remove(item)
                if item in self.seleccion:
                    self.seleccion.remove(item)
                borrado = True
        if borrado:
            self.update()

    # ------------------------------------------------------------------ #
    # texto en línea

    def abrir_editor_texto(self, pos: QPointF, existente: an.TextItem | None = None):
        """caja de texto que se escribe directamente sobre la imagen, al
        tamaño que tendrá en la vista con el zoom actual."""
        self.commit_texto()
        zoom = self._zoom_vista()
        editor = QLineEdit(self)
        editor.setPlaceholderText(t("tool.text_placeholder"))
        fuente = self.fuente if existente is None else existente.font
        vista = QFont(fuente)
        vista.setPointSizeF(max(1.0, fuente.pointSizeF() * zoom))
        editor.setFont(vista)
        color = self.color if existente is None else existente.color
        # sin caja ni fondo, y con la fuente dentro del propio estilo: la hoja
        # de estilos global fija 13px y pisaría el setFont, dejando el texto
        # chico mientras se escribe
        editor.setStyleSheet(
            f"background: transparent; border: none; color: {color.name()};"
            f" font-family: '{vista.family()}'; font-size: {vista.pointSizeF():.0f}pt;"
            f" font-weight: {'bold' if vista.bold() else 'normal'};"
            f" font-style: {'italic' if vista.italic() else 'normal'};")
        posicion = pos
        if existente is not None:
            editor.setText(existente.text)
            posicion = existente.pos
            self.items.remove(existente)
            if existente in self.seleccion:
                self.seleccion.remove(existente)
        editor.move(int(posicion.x() * zoom) - 4, int(posicion.y() * zoom) - 6)
        editor.setMinimumWidth(180)
        editor.show()
        editor.setFocus()
        editor.returnPressed.connect(self.finalizar_texto)
        self._editor = editor
        self._editor_pos = QPointF(posicion)

    def commit_texto(self) -> an.TextItem | None:
        """confirma el texto en edición y devuelve el elemento creado."""
        if self._editor is None:
            return None
        texto = self._editor.text().strip()
        fuente = QFont(self._editor.font())
        fuente.setPointSizeF(max(1.0, fuente.pointSizeF() / self._zoom_vista()))
        self._editor.deleteLater()
        self._editor = None
        nuevo = None
        if texto:
            nuevo = an.TextItem(self._editor_pos, texto, fuente, self.color)
            self.agregar(nuevo)
        self.update()
        return nuevo

    def finalizar_texto(self):
        """esc, enter o un clic afuera confirman el texto y lo dejan
        seleccionado, con la herramienta en selección."""
        nuevo = self.commit_texto()
        if nuevo is not None:
            self.seleccion = [nuevo]
            self._pedir_herramienta("select")
            self._seleccion_cambio()
            self.update()

    # ------------------------------------------------------------------ #
    # pulsar

    def _press_herramienta(self, punto: QPointF, shift: bool, alt: bool):
        """resuelve el clic según la herramienta activa."""
        if self.tool == "select":
            self._press_seleccion(punto, shift, alt)
        elif self.tool == "text":
            if self._en_zona(punto):
                self.abrir_editor_texto(punto)
        elif self.tool == "eraser":
            self._arrastre = {"modo": "borrar"}
            self._borrar_en(punto)
        else:
            self._press_dibujo(punto)

    def _press_seleccion(self, punto: QPointF, shift: bool = False, alt: bool = False):
        """con la herramienta de selección, el clic resuelve en orden: un
        tirador del elemento único, un elemento para tomarlo, o el vacío,
        donde nace el recuadro elástico."""
        if not (self._tomar_tirador(punto) or self._tomar_objetivo(punto, shift, alt)):
            self._iniciar_banda(punto, shift)

    def _tomar_tirador(self, punto: QPointF) -> bool:
        unico = self.activo
        if unico is None:
            return False
        tolerancia = an.TOLERANCIA_TIRADOR / self._zoom_vista()
        for i, tirador in enumerate(unico.handles()):
            if (tirador - punto).manhattanLength() <= tolerancia:
                self._arrastre = an.iniciar_tirador(unico, i)
                return True
        return False

    def _objetivo_en(self, punto: QPointF) -> an.Item | None:
        """el elemento más arriba bajo el punto. el trazo de ocultar no se
        toma ni se mueve: solo el borrador lo quita."""
        for item in reversed(self.items):
            if not isinstance(item, an.PixelateItem) and item.contains(punto):
                return item
        return None

    def _tomar_objetivo(self, punto: QPointF, shift: bool, alt: bool) -> bool:
        """toma el elemento bajo el cursor para moverlo. con shift se suma o
        se quita de la selección. con alt se duplica lo tomado y se arrastra
        la copia."""
        objetivo = self._objetivo_en(punto)
        if objetivo is None:
            return False
        if alt:
            base = self.seleccion if objetivo in self.seleccion else [objetivo]
            copias = [an.clonar(i) for i in base]
            self.items.extend(copias)
            self.rehechos.clear()
            self.seleccion = copias
        elif shift:
            if objetivo in self.seleccion:
                self.seleccion.remove(objetivo)
            else:
                self.seleccion.append(objetivo)
        elif objetivo not in self.seleccion:
            self.seleccion = [objetivo]
        self._seleccion_cambio()
        if self.seleccion:
            self._arrastre = {"modo": "mover", "inicio": punto,
                              "antes": [(i, an.snapshot(i)) for i in self.seleccion]}
        return True

    def _iniciar_banda(self, punto: QPointF, shift: bool):
        """el vacío abre un recuadro elástico que toma todo lo que abarque."""
        if not shift:
            self.seleccion = []
            self._seleccion_cambio()
        self._banda = QRectF(punto, punto)
        self._arrastre = {"modo": "banda", "origen": punto}

    def _crear_item(self, punto: QPointF) -> an.Item | None:
        """el elemento nuevo de la herramienta activa, con el estilo vigente."""
        if self.tool == "shape":
            nuevo = an.SHAPES[self.forma][1](QRectF(punto, punto), self.color, self.ancho)
        elif self.tool == "line":
            nuevo = an.LineItem(punto, punto, self.color, self.ancho)
        elif self.tool == "arrow":
            nuevo = an.LineItem(punto, punto, self.color, self.ancho, self.cap_inicio, self.cap_fin)
        elif self.tool == "brush":
            return self._con_opacidad(an.BrushItem(punto, self.color, self.ancho))
        elif self.tool == "pixelate":
            return self._con_opacidad(an.PixelateItem(
                punto, self.imagen, self._dpr, self.pixel_modo, self.pixel_cantidad, self.pixel_grosor))
        else:
            return None
        nuevo.dash = self.dash
        return self._con_opacidad(nuevo)

    def _con_opacidad(self, item: an.Item) -> an.Item:
        item.opacity = self.opacidad
        return item

    def _press_dibujo(self, punto: QPointF):
        if not self._en_zona(punto):
            return
        nuevo = self._crear_item(punto)
        if nuevo is None:
            return
        self.agregar(nuevo)
        self._arrastre = {"modo": "crear", "item": nuevo, "origen": punto}

    # ------------------------------------------------------------------ #
    # arrastrar y soltar

    def _mover_cursor(self, punto: QPointF, shift: bool, alt: bool) -> bool:
        """sigue al cursor. devuelve True si había un arrastre en curso y ya
        lo resolvió, y False si solo se está pasando el mouse por encima."""
        # el círculo de tamaño sigue al cursor con el ocultar y el borrador;
        # el pincel normal no lleva nada alrededor
        if self.tool in ("pixelate", "eraser"):
            self.cursor_pincel = punto
            self.update()
        if not self._arrastre:
            return False
        self._arrastrar(punto, shift, alt)
        return True

    def _arrastrar(self, punto: QPointF, shift: bool, alt: bool) -> bool:
        """aplica el arrastre en curso, si es de los comunes a los editores."""
        modo = self._arrastre["modo"]
        if modo == "borrar":
            self._borrar_en(punto)
        elif modo == "crear":
            an.arrastrar_creacion(self._arrastre["item"], self._arrastre.get("origen"), punto, shift, alt)
        elif modo == "mover":
            an.arrastrar_mover(self._arrastre, punto, shift)
        elif modo == "tirador":
            if self.activo is not None:
                an.arrastrar_tirador(self.activo, self._arrastre, punto, shift, alt)
        elif modo == "banda":
            self._banda = QRectF(self._arrastre["origen"], punto).normalized()
        else:
            return False
        self.update()
        return True

    def _soltar(self):
        """cierra el arrastre común: confirma lo recién dibujado o toma lo
        que abarcó el recuadro elástico."""
        if not self._arrastre:
            return
        modo = self._arrastre["modo"]
        if modo == "crear":
            item = self._arrastre["item"]
            if isinstance(item, an.PixelateItem):
                # el trazo de ocultar deja de marcarse en azul al soltar
                item.editando = False
            caja = item.bounding()
            if caja.width() < 8 and caja.height() < 8:
                # un clic sin arrastre deja una figura de tamaño cero que solo
                # estorba; se descarta en silencio
                if item in self.items:
                    self.items.remove(item)
            elif self.tool not in _HERRAMIENTAS_CONTINUAS:
                # lo recién dibujado queda tomado y la herramienta pasa a
                # selección, lista para acomodarlo
                self.seleccion = [item]
                self._pedir_herramienta("select")
                self._seleccion_cambio()
        elif modo == "banda":
            if self._banda is not None:
                for it in self.items:
                    if (not isinstance(it, an.PixelateItem) and it not in self.seleccion
                            and self._banda.intersects(it.bounding())):
                        self.seleccion.append(it)
                self._seleccion_cambio()
            self._banda = None
        self._arrastre = None
        self.update()

    # ------------------------------------------------------------------ #
    # cursor y pintura comunes

    def _cursor_sobre_elementos(self, punto: QPointF) -> bool:
        """con la herramienta de selección, el cursor anticipa qué se puede
        agarrar: la flechita de redimensión sobre un tirador y la mano
        abierta sobre un elemento. devuelve False si no hay nada agarrable."""
        unico = self.activo
        if unico is not None:
            tolerancia = an.TOLERANCIA_TIRADOR / self._zoom_vista()
            for i, tirador in enumerate(unico.handles()):
                if (tirador - punto).manhattanLength() <= tolerancia:
                    self.setCursor(an.cursor_tirador(unico, i))
                    return True
        if any(item.contains(punto) for item in self.items):
            self.setCursor(Qt.OpenHandCursor)
            return True
        return False

    def _pintar_cursor_pincel(self, pintor):
        """el círculo del tamaño del pincel de ocultar o del borrador."""
        if self.tool in ("pixelate", "eraser") and self.cursor_pincel is not None:
            grosor = self.pixel_grosor if self.tool == "pixelate" else self.borrador_grosor
            an.pintar_circulo_pincel(pintor, self.cursor_pincel, grosor)

    def _pintar_banda(self, pintor, acento: QColor, z: float = 1.0):
        """el recuadro elástico mientras se arrastra."""
        if self._banda is None:
            return
        tinta = QColor(acento)
        tinta.setAlpha(40)
        pintor.setPen(QPen(acento, 1 / z))
        pintor.setBrush(tinta)
        pintor.drawRect(self._banda)
        pintor.setBrush(Qt.NoBrush)

    def _salir_del_lienzo(self):
        """el círculo del pincel no debe quedar dibujado en el último punto
        cuando el mouse se va."""
        if self.cursor_pincel is not None:
            self.cursor_pincel = None
            self.update()
