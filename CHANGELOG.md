# Historial de cambios

Este documento recoge los cambios importantes de Screenshot Plus, de la versión más reciente a la más antigua. Cada versión publicada tiene además su entrada en las [releases del repositorio](https://github.com/Cris223511/screenshot-plus/releases), donde están las descargas.

El formato sigue la convención de [Keep a Changelog](https://keepachangelog.com/es/) y el versionado es [semántico](https://semver.org/lang/es/). El primer número marca los cambios mayores, el segundo las funciones nuevas y el tercero las correcciones.

## 1.4.1 (2026-12-02)

- **Cruz también al trazar la zona.** Mientras se arrastra el mouse para elegir la zona de la captura, las líneas guía cruzan ahora toda la pantalla por la esquina que se mueve, igual que al cambiar el tamaño de una selección ya hecha. Desaparecen al soltar.
- **Líneas guía más finas.** El halo claro que acompaña a las líneas pasa de 3 a 2 píxeles y es más transparente, de modo que la cruz se ve más delgada y deja ver mejor lo que hay debajo.

## 1.4.0 (2026-12-01)

- **Formas como herramienta inicial.** Al terminar de elegir la zona, el editor queda con la herramienta de formas activa y el rectángulo listo para dibujar. Solo se muestran las opciones de color, grosor, trazo y opacidad. La barra con las demás formas ya no se abre sola. Aparece con un segundo clic sobre el botón de formas, o con la tecla S cuando la herramienta ya está activa. Al volver a las formas desde otra herramienta se conserva la última forma elegida.
- **Las formas no se seleccionan al dibujarlas.** Después de dibujar una forma, la herramienta sigue siendo la de formas, de modo que se pueden dibujar varias seguidas. Para editarlas hay que pasar a la herramienta de selección. Las líneas y las flechas mantienen su comportamiento anterior. El cambio se aplica también al editor de la captura con desplazamiento.
- **Lupa al cambiar el tamaño de la selección.** La lupa que amplía los píxeles bajo el cursor vuelve a aparecer al arrastrar un tirador de una selección ya hecha, y no solo al trazarla por primera vez. Se coloca en la esquina del cursor que no quede detrás de la barra de herramientas.
- **Líneas guía al redimensionar.** Mientras se mueve un borde de la selección, una línea cruza toda la pantalla por ese borde. Con un borde horizontal se ve una línea horizontal, con uno vertical una línea vertical y con una esquina las dos, como los ejes de un editor de diseño. Permiten medir y recortar de forma simétrica.
- **Actualizaciones y lista de versiones.** La comprobación de actualizaciones y la ventana de versiones fallaban con el aviso de revisar la conexión en equipos donde Windows aún no tenía cargado el certificado raíz de GitHub. Python solo reconoce los certificados que el sistema ya tiene, y Windows descarga los que faltan únicamente cuando los pide un navegador. Ahora, si la verificación con el sistema falla, la consulta se repite con un paquete de certificados incluido en la aplicación. En las versiones anteriores el problema persiste, por lo que en esos equipos la versión nueva debe descargarse a mano desde las releases.
- **Código reorganizado.** El editor de la captura de región y el editor de la captura con desplazamiento comparten ahora un único motor de anotación, que reúne el dibujo, la selección, el movimiento, la edición en conjunto, el deshacer y el texto. La barra de herramientas pasa a un módulo propio y el modo presentación se divide en la pantalla pausada y su coordinador. Las operaciones de arrastre y la geometría de los tiradores se definen una sola vez y también las usa la pizarra. Se elimina el código repetido y se retiran las importaciones sin uso. Las funciones de la aplicación no cambian.
- **Correcciones menores.** En el editor con zoom, la zona de agarre de los tiradores se ajusta al nivel de ampliación. Una línea o forma que empieza exactamente en la esquina superior izquierda ya respeta la tecla Shift. En la pizarra, las líneas respetan las teclas Shift y Alt igual que las flechas.
- **Pruebas y repositorio.** Se añaden pruebas automáticas del editor, de la pizarra y de la geometría de las anotaciones, una integración continua en GitHub, un script para regenerar las capturas del README y una configuración de ruff. El README, el historial de cambios y el manual se reescriben con el mismo formato que los demás proyectos.

## 1.3.0 (2026-10-10)

- **Atajos globales fiables.** El motor anterior llevaba una cuenta propia de las teclas pulsadas. Si se perdía el aviso de una tecla soltada, por ejemplo al bloquear la sesión, al cambiar de ventana con Alt + Tab o ante una ventana con privilegios, la cuenta conservaba una tecla que ya no estaba pulsada y el atajo dejaba de responder hasta reiniciar la aplicación. Ahora se consulta el estado real del teclado en cada pulsación. Además, Windows retira sin avisar un gancho de teclado que tarda en responder, algo frecuente justo al arrancar, por lo que el gancho se vuelve a instalar cada pocos segundos.
- **Atajos con otras teclas pulsadas.** Un atajo se ejecuta aunque haya otras teclas sostenidas. Con Tab, Q o cualquier otra tecla mantenida, Alt + A realiza la captura igualmente.
- **Atajos que no llegan a la aplicación abierta.** Antes, la combinación Alt + A también se procesaba dentro del programa que estaba en primer plano. Ahora se atiende solo en Screenshot Plus, y pulsar y soltar Alt por sí solo sigue funcionando con normalidad en cada aplicación.
- **Teclas bloqueadas durante la captura.** En la captura de región, de pantalla o de ventana, y mientras la pantalla está pausada en el modo presentación, quedan bloqueadas las combinaciones que sacarían al usuario de la captura. Son la tecla Windows y sus combinaciones, Alt + Tab, Alt + Esc, Alt + F4, Alt + Espacio y Ctrl + Esc. Esc, Ctrl + C, Ctrl + S y el resto de las teclas de la aplicación siguen funcionando. Windows no permite bloquear Ctrl + Alt + Supr ni Windows + L.
- **Primera captura más rápida.** La lista de tipografías del sistema se armaba completa en cada captura y, con el equipo recién iniciado, enumerarlas tardaba varios segundos. Ahora se carga solo al elegir la herramienta de texto. Además, unos segundos después de arrancar la aplicación se precargan en segundo plano las bibliotecas de Windows que la captura necesita.
- **Barra propia para las figuras.** Al pulsar la herramienta de figuras queda activo el rectángulo, listo para dibujar, y sobre la barra de herramientas aparece una barra aparte con todas las figuras. Al elegir una, esa barra se cierra. Antes se abría un menú desplegable. Un segundo clic abre o cierra la barra, y la tecla S hace lo mismo.
- **Opción Reiniciar.** Se añade en el menú del panel y en el de la bandeja. La aplicación se cierra y se vuelve a abrir sola. Si estaba oculta en la bandeja, vuelve a abrirse oculta.

## 1.2.8 (2026-07-17)

- **Arranque oculto con Windows.** Al encender el equipo, la aplicación debe iniciarse en segundo plano y quedar en la bandeja del sistema, igual que cuando se cierra con la X sin dejar de ejecutarse. En cambio, el panel aparecía. El arranque automático se registra por dos vías, la clave del registro y un acceso directo en la carpeta de Inicio, y ambas se disparan al encender. La primera copia arrancaba oculta, pero la segunda, al detectar que ya había una en marcha, le pedía mostrar el panel. Ahora ese aviso distingue el arranque en segundo plano de un doble clic normal. Al encender el equipo la aplicación permanece oculta en la bandeja, y solo un doble clic sobre el ejecutable trae el panel al frente.

## 1.2.7 (2026-07-17)

- **Instalación de actualizaciones verificada.** Si la descarga del ejecutable nuevo se cortaba a medias, se instalaba igualmente y la aplicación fallaba al abrir con un error de carga de librerías. Ahora, antes de reemplazar nada, se comprueba que la descarga esté completa, es decir, que su tamaño coincida con el anunciado, y que sea un ejecutable válido. Si alguna comprobación falla, no se instala. Además, el reemplazo espera unos segundos y reintenta si es necesario, para que la versión nueva arranque correctamente la primera vez.
- **Editor de captura con desplazamiento equiparado.** Pasa a tener la misma lógica y las mismas opciones que el editor de la captura de región. Incorpora la selección múltiple, con Shift + clic para sumar o quitar elementos y un recuadro elástico que toma todo lo que abarca. También incorpora la edición en conjunto, de modo que color, grosor, trazo, remates, opacidad y las opciones de texto se aplican a todo lo seleccionado. Las demás herramientas ya eran comunes a ambos editores.
- **Tema en el editor.** La ventana del editor no cambiaba con el modo oscuro y sus botones quedaban apagados. Ahora adopta el tema claro u oscuro y los controles se distinguen con claridad.
- **Zoom y herramienta de mano.** La imagen se puede acercar y alejar con los botones o con Ctrl + rueda, que acerca hacia el punto bajo el cursor. La herramienta de mano, con la tecla H o con el botón central del ratón, permite desplazar la vista cuando la imagen está ampliada.
- **Cursores del recorte.** Al pasar por los tiradores aparece la flecha de redimensión que corresponde a cada lado. Dentro de la selección aparece la mano para moverla, igual que en la captura de región.

## 1.2.6 (2026-07-17)

- **Imagen ajustada al abrir.** Una captura larga puede medir miles de píxeles, por lo que al abrir el editor la vista se aleja lo necesario para mostrar la imagen completa.
- **Controles de zoom.** Un botón acerca la imagen para ver el detalle y otro la aleja. El alejamiento llega como máximo hasta el ajuste que muestra toda la imagen. El porcentaje actual se muestra entre ambos botones.
- **Herramienta de recorte.** Al activarla aparece un recuadro con tiradores, igual que una selección, que abarca toda la imagen por defecto. Se ajusta arrastrando sus bordes o moviéndolo, y al copiar o guardar la imagen queda recortada a esa zona. Si no se modifica, se exporta completa.
- **Barra de herramientas con tamaño fijo.** Al maximizar la ventana, los botones se repartían por todo el ancho. Ahora quedan juntos a la izquierda, con tamaño fijo, y los controles de zoom y recorte quedan a la derecha.

## 1.2.5 (2026-07-17)

- **Instalación de actualizaciones desde la aplicación.** Cuando hay una versión más reciente, se ofrece descargarla e instalarla sin salir de la aplicación. Esta descarga el ejecutable nuevo con una barra de progreso, se cierra y se vuelve a abrir ya actualizada, mediante un pequeño script que espera al cierre y reemplaza el archivo. Se mantiene la opción de abrir la página de descarga. La instalación automática solo está disponible en el ejecutable, y al ejecutar desde el código fuente se abre la página, como antes.
- **Ventana Ver versiones.** Consulta las publicaciones del repositorio en GitHub y muestra el historial completo con la fecha y las notas de cada versión, con el mismo diseño que el manual. Es de solo lectura, y la información se obtiene de la API pública sin ningún dato fijado en el código.
- **Versión en la bandeja.** El ícono de la bandeja del sistema muestra el número de versión instalada al pasar el cursor por encima.

## 1.2.4 (2026-07-16)

La captura con desplazamiento se rehace por dentro, porque en la versión anterior seguía sin funcionar de forma fiable.

- **Desplazamiento sin freno.** La aplicación reemplazaba cada giro de la rueda por uno más corto para que el contenido avanzara despacio, y esa reinyección podía repetirse en cadena y sobrecargar el procesador. Ahora el giro de la rueda pasa directamente a la ventana de atrás y la desplaza a su velocidad normal, sin intermediarios.
- **Entrada confinada a la captura.** Mientras la captura está activa, los clics y el teclado se bloquean por completo, de modo que no es posible cambiar de pestaña ni pasar a otra ventana o a otro monitor por accidente. Solo responden las teclas necesarias, que son Esc para cancelar, Enter para abrir el editor, Ctrl + C para copiar y cerrar, y Ctrl + S para guardar y cerrar. A la ventana de atrás solo llega el giro de la rueda, que es lo que permite registrar el desplazamiento.
- **Velo en todos los monitores.** La capa de oscurecimiento cubre ahora todos los monitores y no solo el principal, por lo que con dos pantallas el resto del escritorio también queda atenuado.
- **Vista previa correcta con dos monitores.** La vista previa mostraba una imagen equivocada u oscura porque el cálculo de la zona a capturar no tenía en cuenta la posición del escritorio virtual y se leía una región distinta de la seleccionada. Ahora la vista previa muestra exactamente la zona elegida.
- **Botones de la ventana de control.** Finalizar y Cancelar vuelven a responder al clic. El bloqueo de clics identificaba la ventana propia comparando coordenadas entre monitores con distinto escalado, y eso fallaba. Ahora se reconoce de forma directa la ventana que está bajo el cursor.

## 1.2.3 (2026-07-16)

- **Clics bloqueados durante la captura con desplazamiento.** El velo dejaba pasar el ratón por completo, de modo que un clic podía llegar a la ventana de atrás y sacar al usuario de la captura. Ahora un filtro bloquea los clics mientras la captura está activa, salvo los que caen sobre el panel de control, y solo Esc cancela.
- **Uso excesivo del procesador.** El desplazamiento lento podía disparar el uso del procesador y dejar el equipo casi bloqueado. Para frenar la rueda se reinyectaba una versión más corta del giro y, cuando el sistema no reconocía esa inyección propia, el filtro la tomaba como un giro nuevo y la reinyectaba sin fin. Ahora cada rueda inyectada queda contabilizada por la propia aplicación, de modo que se reconoce al volver por el gancho y nunca puede realimentarse.
- **Unión correcta de los fotogramas.** La unión producía imágenes de una altura imposible y con partes repetidas. El desplazamiento se medía con el signo invertido, así que al desplazarse hacia abajo la imagen se pegaba como si fuera hacia arriba y el contenido se duplicaba sin parar. Se corrigió el signo, se añadieron límites que descartan los saltos sin solape y un tope de altura, y la medición del calce se aligeró para no cargar el equipo en cada captura.
- **Vista previa del extremo nuevo.** La vista previa muestra ahora el extremo recién unido, abajo cuando el desplazamiento es hacia abajo y arriba cuando es hacia arriba.
- **Cierre más corto de lo capturado.** Durante la captura, Ctrl + C copia y termina, Ctrl + S guarda y termina, y Enter abre el editor para anotar antes de decidir. En ese editor, copiar o guardar también cierra y da el flujo por concluido.

## 1.2.2 (2026-07-16)

- **Arranque junto a Windows.** En muchos equipos el arranque no se producía al iniciar sesión. Hasta ahora solo se registraba una entrada en la clave de inicio del registro y, con un ejecutable portable y sin firma, esa vía no siempre bastaba. La aplicación se registra ahora por dos medios, la clave del registro y un acceso directo en la carpeta de Inicio. Además, retira del propio `.exe` la marca de descarga desde internet, que provocaba que SmartScreen bloqueara el inicio automático. La aplicación arranca minimizada en la bandeja del sistema, sin abrir la ventana.
- **Cierre de la captura de región al guardar.** Antes, tras guardar una zona con Ctrl + S, se cerraba el diálogo de archivo, pero el recorte y su capa oscura permanecían en pantalla y había que cerrarlos manualmente. Ahora, en cuanto se confirma el guardado, se cierra toda la superposición y la aplicación regresa a su estado anterior, la bandeja o el panel. El editor de captura larga y la pizarra permanecen abiertos, porque en ellos resulta útil continuar el trabajo.
- **Escape cancela a la primera pulsación.** Cuando la captura de región se activaba con el atajo desde otra aplicación, la superposición no siempre recibía el foco del teclado, de modo que el primer Esc se perdía y era necesario pulsarlo varias veces. Ahora la superposición reclama el foco en cuanto aparece, y Esc cancela al primer intento en todos los casos.
- **Atajos globales exactos.** Los atajos responden únicamente a la combinación exacta. Si el atajo configurado es Alt + A, la pulsación de Ctrl + Alt + A ya no lo activa, y tampoco lo hace si había otra tecla pulsada con anterioridad. El criterio se aplica a cualquier atajo definido.
- **Captura con desplazamiento rehecha.** La vista previa mostraba en ocasiones una zona distinta de la seleccionada, porque la máscara de recorte de la capa oscura quedaba desplazada en pantallas con escalado y el área que se movía no coincidía con la que se capturaba. Ahora se emplea una capa que deja pasar el ratón en su totalidad, sin máscara, de manera que lo que se ve desplazarse coincide con exactitud con lo que se captura. La unión de los fotogramas funciona en ambos sentidos, con acumulación por encima al subir y por debajo al bajar, sin repetición ni recorte, y descarta los fotogramas casi vacíos que deterioraban el resultado.

## 1.2.1 (2026-07-13)

- **Fallo de arranque del ejecutable.** El ejecutable podía cerrarse nada más abrirse, unas veces sí y otras no. El origen era un conflicto entre pynput y PySide6 durante la importación. pynput incluye la librería six, y su importador especial hacía que el sistema de inspección de módulos de PySide6 (shiboken) fallara con un error al armar la representación textual de ese módulo, lo que interrumpía el arranque antes de que apareciera la ventana. Esta versión no cambia ninguna función respecto a la 1.2.0.
- **Corrección aplicada.** Se refuerza esa inspección para que trate el caso como un módulo sin archivo fuente y evite la representación que fallaba. El arranque queda estable.
- **Empaquetado más limpio.** La compilación limpia la caché de PyInstaller en cada ejecución, para descartar paquetes a medio generar que también podían producir un ejecutable defectuoso.

## 1.2.0 (2026-07-13)

- **Selección múltiple.** Con la herramienta de selección, Shift + clic añade o quita elementos uno a uno. Arrastrar sobre una zona vacía traza un recuadro elástico que selecciona todo lo que abarca.
- **Edición en conjunto.** Con varios elementos seleccionados, los cambios de color, grosor u opacidad se aplican a todos a la vez, y Supr los borra en bloque. Si los elementos son de distinto tipo, la barra muestra solo las opciones válidas para todos. Un texto y una línea, por ejemplo, comparten color y opacidad, pero no grosor, porque el texto no lo tiene.
- **Atajos de herramientas.** Cada herramienta se activa con una letra. V es la selección, S las formas, L la línea, F la flecha, B el pincel, T el texto, P ocultar y E el borrador.
- **Borrador.** La herramienta E quita las anotaciones que toca su círculo, y su grosor es ajustable.
- **Pincel de ocultar rehecho.** El trazo se dibuja con contorno azul y, al soltar, la zona queda pixelada o difuminada según la preferencia, con intensidad y grosor ajustables. No se selecciona ni se mueve, y solo el borrador lo elimina. Con Shift, tanto este pincel como el pincel normal trazan una línea recta desde el punto de partida.
- **Recorte más preciso.** Un tirador dedicado desplaza la zona seleccionada, en lugar de arrastrarla por su interior, para evitar moverla de forma accidental al copiar. El recorte se ajusta contra un ancla fija, con un tamaño mínimo, y se invierte si se cruza el lado opuesto, sin bloquearse. Cada tirador de redimensionado muestra su cursor direccional, y una lupa de aumento acompaña al cursor durante la selección para acertar el borde exacto. Un círculo bajo el cursor marca el área que cubrirán el pincel de ocultar y el borrador.
- **Barra de herramientas del editor.** Se recoloca en tiempo real mientras se mueve o redimensiona el recorte y nunca queda por encima de él. Cuando el recorte queda pegado al borde inferior de la pantalla, la barra se coloca en vertical a un lado. Los controles de cada herramienta pasan a un panel flotante bajo la barra, por lo que esta ya no se ensancha cuando aparecen.
- **Confirmación al salir.** Si se sale con Esc después de haber dibujado algo, la aplicación pregunta antes de descartarlo. La pregunta incluye la opción de no volver a preguntar, que comparte con la pizarra de presentación.
- **Mejoras en el modo presentación.** Hereda el pincel de ocultar y la edición conjunta con opciones comunes. El trazo de ocultar tampoco se puede mover y solo se quita con el borrador. Los atajos del panel se desactivan únicamente ante juegos y aplicaciones a pantalla completa, y ante un navegador a pantalla completa siguen activos.
- **Comportamiento de la aplicación.** Los atajos de captura responden en todo momento, incluso sobre juegos y navegadores a pantalla completa. Cuando Windows abre la aplicación al iniciar sesión, esta queda minimizada en la bandeja y no muestra el panel. Al terminar una captura, el teclado vuelve a la ventana que estaba en uso, ya sea un navegador o un documento. El anclaje del panel al frente viene desactivado por defecto, y las posiciones de los paneles se recuerdan entre sesiones.
- **Restablecer en las opciones.** Un botón devuelve los ajustes generales a su estado inicial, sin borrar ninguna captura ni cambiar la carpeta de guardado. Otro botón restablece solo los atajos.
- **Capturador de atajos.** El nuevo campo para registrar atajos tiene un indicador de grabación que late con suavidad, muestra las teclas conforme se pulsan y permite cancelar.
- **Opciones de herramientas por sesión.** El color, el grosor, la intensidad del pixelado y las demás opciones de las herramientas ya no se guardan en disco y se reinician en cada sesión. La configuración general sí se conserva.
- **Selector de idiomas.** Se desplaza con suavidad y resalta la opción al pasar el cursor.
- **Pixelado estable.** Al repasar la misma zona con el pincel de ocultar, el pixelado se intensificaba. Ahora se mantiene igual y, cuando se cambia la intensidad, prevalece el trazo de encima.
- **Difuminado dentro del contorno.** Antes podía pintarse más allá de la selección. Ahora queda recortado a ella.
- **Pincel sin relleno negro.** Un trazo que se cruzaba consigo mismo rellenaba su interior mientras se dibujaba. Ahora solo traza la línea.
- **Redimensionado sin bloqueos.** Al reducir mucho el recorte o cruzar el lado opuesto, el redimensionado se bloqueaba. Ahora continúa, invierte el sentido y respeta un tamaño mínimo.
- **Panel minimizado.** Volvía a mostrarse al capturar, copiar o cerrar. Ahora permanece oculto hasta que se abre de forma deliberada.
- **Guardar sin cerrar el editor.** Ctrl + S cerraba la edición. Ahora el diálogo se abre encima y permite continuar.
- **Esc sin selección previa.** Antes no cancelaba la captura hasta mover el ratón. Ahora cancela desde el primer momento.
- **Foco tras capturar.** El teclado no regresaba a la ventana anterior. Ahora vuelve a la aplicación que estaba en uso.

## 1.1.0 (2026-07-09)

- **Editor de anotaciones ampliado.** Incorpora ocho formas, líneas y flechas con remate configurable en cada extremo y cinco estilos de trazo. El texto admite todas las tipografías del sistema, además de subrayado, tachado, espaciado, rotación, fondo, sombra, contorno y opacidad. También se pueden pegar imágenes. Todo elemento queda seleccionado al dibujarlo y se edita en vivo, con Shift para enderezar y proporcionar, Alt para crecer desde el centro y Alt + arrastre para duplicar.
- **Pizarra de presentación por pausa.** El panel lateral queda flotante y se minimiza a un distintivo, y la pantalla se congela al activar una herramienta. Incluye panel de propiedades, puntero láser con estela configurable y atajos globales Alt + letra. Estos atajos siguen activos con el panel minimizado y se desactivan ante juegos a pantalla completa.
- **Formatos de guardado.** Se ofrecen catorce formatos, entre ellos WEBP, AVIF, HEIC e ICO.
- **Idiomas.** Se suman el japonés, el chino y el ruso, para un total de nueve idiomas.
- **Mejoras de interfaz.** El selector de color usa el idioma de la aplicación, los globos de ayuda y el manual tienen diseño propio, el tema oscuro es homogéneo en todos los paneles y se incorpora un logotipo nuevo.

## 1.0.0 (2026-07-05)

- **Captura por región.** Incluye un editor de anotaciones con formas, líneas y flechas con remates y estilos, pincel, texto y pixelado, además de una selección que se mueve y se redimensiona.
- **Pantalla completa y ventana activa.** Ambas capturas usan el mismo editor que la captura por región.
- **Captura con desplazamiento.** La unión de los fotogramas tolera el ruido visual, y al terminar se abre un editor con desplazamiento.
- **Modo presentación en vivo.** Ofrece un panel lateral anclable, zoom en tiempo real, puntero láser con estela y dibujo.
- **Interfaz y sistema.** La interfaz está disponible en seis idiomas con cambio instantáneo y tiene tema claro y oscuro. El panel puede quedar siempre al frente mediante el anclaje. Se incluyen notificaciones animadas, instancia única, arranque con Windows y comprobación de actualizaciones contra las releases del repositorio.
- **Ejecutable portable.** Se genera con `scripts/build.bat`.
