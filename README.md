<p align="center">
  <img src="assets/logo/logo.png" alt="logo de Screenshot Plus" width="120">
</p>

<h1 align="center">Screenshot Plus</h1>

<p align="center">
  <b>Capturas de pantalla para Windows con editor de anotaciones, captura con desplazamiento y modo presentación.</b>
  Se captura una región, se marca con formas, flechas o texto y se copia o se guarda.
  <i>Es gratuito, de código abierto y se entrega como un único ejecutable portable.</i>
</p>

<p align="center">
  <a href="README.md">Español</a> · <a href="README.en.md">English</a>
</p>

<p align="center">
  <a href="https://github.com/Cris223511/screenshot-plus/actions/workflows/ci.yml"><img src="https://github.com/Cris223511/screenshot-plus/actions/workflows/ci.yml/badge.svg" alt="estado de la integración continua"></a>
  <a href="https://github.com/Cris223511/screenshot-plus/releases/latest"><img src="https://img.shields.io/github/v/release/Cris223511/screenshot-plus?label=versi%C3%B3n&color=2f7df6" alt="última versión"></a>
  <a href="https://github.com/Cris223511/screenshot-plus/releases"><img src="https://img.shields.io/github/downloads/Cris223511/screenshot-plus/total?label=descargas&color=2f7df6" alt="descargas"></a>
  <img src="https://img.shields.io/badge/Windows-10%20%7C%2011-2f7df6" alt="windows 10 y 11">
  <img src="https://img.shields.io/badge/Python-3.10+-2f7df6" alt="python 3.10 o superior">
  <a href="LICENSE"><img src="https://img.shields.io/badge/licencia-MIT-green" alt="licencia MIT"></a>
</p>

---

## Descarga

La última versión se descarga desde la sección de [releases](https://github.com/Cris223511/screenshot-plus/releases/latest). El archivo `ScreenshotPlus.exe` se ejecuta directamente, sin instalador, sin cuenta de usuario y sin funciones de pago. Los cambios de cada versión están en el [historial de cambios](CHANGELOG.md).

Windows SmartScreen puede mostrar el aviso «Windows protegió su PC» la primera vez que se ejecuta el archivo, porque el ejecutable no cuenta con un certificado de firma de código. Para abrirlo hay que pulsar **Más información** y después **Ejecutar de todas formas**. El código fuente completo está en este repositorio para quien desee revisarlo.

<p align="center">
  <img src="assets/screenshots/editor.png" alt="editor de anotaciones sobre una captura de región" width="49%">
  <img src="assets/screenshots/pizarra.png" alt="pizarra de presentación con trazos y panel lateral" width="49%">
</p>

## Características

### Captura

- **Región (Alt + A).** La pantalla se congela y se arrastra un rectángulo sobre la zona deseada. Una lupa amplía los píxeles bajo el cursor y, mientras se arrastra, una cruz fina cruza toda la pantalla por la esquina que se mueve. Al soltar se abre el editor, y la selección se puede mover o cambiar de tamaño con el agarre de su esquina y sus tiradores. Mientras se cambia el tamaño, una línea guía cruza toda la pantalla por el borde que se mueve, para medir y recortar con simetría.
- **Pantalla completa (Alt + S) y ventana activa (Alt + W).** Abren el mismo editor con la zona ya seleccionada.
- **Captura con desplazamiento (Alt + D).** Une en una sola imagen larga el contenido que no cabe en pantalla, como una página web o un documento, mientras se desplaza con la rueda del ratón. Muestra una vista previa en tiempo real, tolera el suavizado de las letras y el parpadeo del cursor, y descarta las porciones repetidas. La imagen resultante se abre en un editor con zoom, mano y recorte.
- **Resolución nativa.** Toda captura se toma a la resolución real del monitor, también con el escalado de Windows al 125 % o al 150 %.
- **Panel fuera de la imagen.** Las ventanas de la aplicación se excluyen de la captura a nivel del sistema, de modo que el panel no aparece en la imagen aunque esté a la vista.

### Editor de anotaciones

- **Formas.** Rectángulo, rectángulo redondeado, elipse, triángulo, rombo, pentágono, hexágono y estrella. Es la herramienta con la que se abre el editor y permite dibujar varias formas seguidas. Un segundo clic en el botón abre la barra con todas las figuras.
- **Líneas y flechas.** El remate de cada extremo se configura por separado (sin remate, flecha, flecha rellena, punto, cuadrado o rombo) y hay cinco estilos de trazo.
- **Pincel y texto.** El pincel traza a mano alzada y con Shift sale recto. El texto admite todas las tipografías instaladas, tamaño, negrita, cursiva, subrayado, tachado, espaciado, rotación, fondo, sombra y contorno.
- **Ocultar información.** Un pincel deja la zona pintada pixelada o difuminada, con la intensidad y el grosor elegidos. El borrador quita las anotaciones que toca.
- **Opacidad e imágenes.** Cualquier elemento admite opacidad, y se pueden pegar imágenes del portapapeles con Ctrl + V.
- **Selección y edición en vivo.** Cada elemento se vuelve a seleccionar para moverlo, cambiarle el tamaño o modificar su color, grosor y estilo. Con Shift se seleccionan varios elementos, y un recuadro elástico toma todos los que abarca. Los cambios se aplican a todo el conjunto y la barra muestra solo las opciones comunes.
- **Modificadores.** Shift endereza las líneas en pasos de 15 grados, mantiene las proporciones y restringe el movimiento a un eje. Alt hace crecer la forma desde su centro y, al arrastrar un elemento, lo duplica.
- **Atajos de una letra.** V selección, S formas, L línea, F flecha, B pincel, T texto, P ocultar y E borrador.
- **Historial.** Deshacer con Ctrl + Z, rehacer con Ctrl + Y, borrar con Supr, copiar con Ctrl + C y guardar con Ctrl + S.

### Pizarra de presentación

Está pensada para clases y reuniones. Un panel lateral permanece sobre las demás ventanas y, al activar una herramienta, congela la pantalla para dibujar sobre ella. Al salir, la pantalla vuelve a su estado normal sin ninguna marca.

- **Herramientas.** Zoom con la rueda, selección, mano, borrador, pincel, línea, flecha, formas, texto, ocultar, resaltador y puntero láser con estela configurable.
- **Panel de propiedades.** Color, grosor, estilos de trazo, remates, opacidad y opciones de texto. Con un elemento seleccionado, los cambios se aplican en vivo.
- **Captura integrada.** Ctrl + C copia la pizarra completa, Ctrl + S la guarda y Ctrl + A recorta y guarda solo la parte elegida.
- **Atajos con el panel reducido.** Cada herramienta responde con Alt más su letra desde cualquier ventana. Se desactivan ante un juego o una aplicación a pantalla completa.

### Aplicación

- **Atajos globales.** Responden con la aplicación en segundo plano, incluso sobre juegos y navegadores a pantalla completa, y todos son personalizables.
- **Nueve idiomas.** Español, inglés, portugués, francés, alemán, italiano, japonés, chino y ruso. El cambio se aplica al instante.
- **Catorce formatos de guardado.** PNG, JPG, JPEG, JFIF, WEBP, GIF, AVIF, BMP, TIFF, TIF, HEIC, HEIF, ICO y TGA, con calidad ajustable en los que la admiten.
- **Apariencia.** Tema claro y oscuro, panel con la opción de mantenerse siempre al frente y notificaciones con animación.
- **Instancia única y arranque con Windows.** Ejecutar el archivo por segunda vez trae al frente la copia que ya está abierta. El arranque con Windows deja la aplicación oculta en la bandeja del sistema.
- **Actualizaciones integradas.** Comprueba las releases de este repositorio, descarga e instala la versión nueva sin salir de la aplicación y muestra el historial de versiones.
- **Carpeta recordada.** La última carpeta de guardado se conserva entre sesiones.

<p align="center">
  <img src="assets/screenshots/panel.png" alt="panel principal de Screenshot Plus" width="70%">
</p>

## Atajos por defecto

| Acción | Atajo |
| ------ | ----- |
| Capturar región | Alt + A |
| Capturar pantalla completa | Alt + S |
| Capturar ventana actual | Alt + W |
| Captura con desplazamiento | Alt + D |
| Panel de presentación | Alt + Z |
| Mostrar u ocultar el panel | Alt + Q |
| Copiar o guardar en el editor | Ctrl + C o Ctrl + S |
| Deshacer o borrar elemento | Ctrl + Z o Supr |

Los atajos globales se cambian en Opciones, en la pestaña Acceso rápido.

## Desarrollo local

Se requiere **Python 3.10** o superior en Windows.

```
git clone https://github.com/Cris223511/screenshot-plus.git
cd screenshot-plus
pip install -r requirements-dev.txt
python main.py
```

| Comando | Qué hace |
| ------- | -------- |
| `python main.py` | Inicia la aplicación. |
| `python -m pytest` | Ejecuta las pruebas automáticas, que corren sin pantalla. |
| `python -m ruff check .` | Revisa el código con ruff. |
| `scripts\build.bat` | Genera `dist\ScreenshotPlus.exe`. |
| `python scripts/generar_capturas.py` | Vuelve a generar las imágenes de este README. |

El script de construcción instala PyInstaller si hace falta, convierte el logo al formato de ícono de Windows y deja el ejecutable en la carpeta `dist`.

## Configuración y datos

- **Preferencias.** Se guardan en `%APPDATA%\ScreenshotPlus\settings.json`.
- **Capturas.** Van por defecto a la subcarpeta `Screenshot Plus` de la carpeta Imágenes del usuario, que se consulta a Windows y funciona en cualquier idioma del sistema.
- **Opciones de las herramientas.** El color, el grosor y la intensidad del pixelado no se guardan y se reinician en cada sesión.

## Privacidad

- La aplicación no recopila datos ni usa cuentas de usuario.
- Solo se conecta a internet cuando el usuario pide comprobar actualizaciones, instalar una versión nueva o ver el historial de versiones. En esos casos consulta la API pública de GitHub.
- Las capturas permanecen en el equipo y solo se guardan donde el usuario lo indica.

## Tecnologías

| Componente | Herramienta | Uso |
| ---------- | ----------- | --- |
| Interfaz | [PySide6](https://doc.qt.io/qtforpython-6/) (Qt) | Ventanas, capas superpuestas, animaciones, temas y bandeja |
| Captura | [mss](https://github.com/BoboTiG/python-mss) | Lectura de la pantalla a resolución nativa, con varios monitores |
| Imagen | [Pillow](https://python-pillow.org/) | Unión de la captura larga, exportación y creación del ícono |
| Atajos globales | [pynput](https://github.com/moses-palmer/pynput) | Teclas que responden con la aplicación en segundo plano |
| Windows | [pywin32](https://github.com/mhammond/pywin32) y ctypes | Ventana activa, registro y exclusión de la captura |
| Empaquetado | [PyInstaller](https://pyinstaller.org/) | Ejecutable portable único |
| Calidad | [pytest](https://pytest.org/) y [ruff](https://docs.astral.sh/ruff/) | Pruebas sin pantalla y revisión del código |

El zoom en vivo de la pizarra es posible porque las ventanas de la aplicación se excluyen de la captura con `WDA_EXCLUDEFROMCAPTURE`. Gracias a eso se puede fotografiar la pantalla unas 25 veces por segundo sin que la aplicación se capture a sí misma.

## Estructura

| Carpeta | Contenido |
| ------- | --------- |
| `main.py` | Punto de entrada y control de instancia única. |
| `src/config/` | Preferencias, rutas y atajos. |
| `src/core/` | Captura, unión de la captura con desplazamiento, portapapeles y guardado. |
| `src/ui/overlays/` | Editor de región con su motor de anotación compartido, barra de herramientas, modelo de anotaciones y modo presentación. |
| `src/ui/` | Ventana principal, editor de ventana, diálogos, widgets y temas. |
| `src/i18n/` | Traductor y los nueve idiomas en JSON. |
| `src/utils/` | Atajos globales, instancia única, arranque con Windows y actualizaciones. |
| `tests/` | Pruebas del editor, de la pizarra y de la geometría de las anotaciones. |
| `scripts/` | Construcción del ejecutable y generación de las capturas del README. |
| `docs/` | Manual de usuario, que también se muestra dentro de la aplicación. |

## Contribuir

Los errores y las propuestas se reciben en los [issues](https://github.com/Cris223511/screenshot-plus/issues). Para aportar código se puede abrir un *pull request*. Antes de enviarlo conviene ejecutar `python -m pytest` y `python -m ruff check .`.

## Licencia

**MIT** © [Cris223511](https://github.com/Cris223511). El texto completo está en el archivo [LICENSE](LICENSE).
