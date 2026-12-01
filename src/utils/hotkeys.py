"""atajos de teclado globales, los que funcionan con la app en segundo plano.

todo pasa por un único hook de teclado de bajo nivel de windows, instalado en
un hilo propio con su bucle de mensajes. a diferencia de una simple escucha, el
hook puede tragarse la tecla: cuando se pulsa un atajo de la app, la
aplicación que el usuario tiene abierta no se entera de nada, y solo reacciona
la captura. por la misma vía, mientras hay una captura en pantalla, las
combinaciones que se escapan al sistema (tecla windows, alt+tab y parientes)
quedan bloqueadas.

tres decisiones importantes de diseño:

  * la coincidencia se hace contra el estado real de los modificadores que
    informa el sistema en ese instante, no contra una lista que la app va
    armando. si una suelta de tecla se perdió (bloqueo de sesión, ventana con
    privilegios, un alt+tab), la lista propia quedaba con una tecla fantasma y
    el atajo dejaba de responder hasta reiniciar; con el estado real eso no
    puede pasar.
  * un atajo se dispara aunque haya otras teclas sostenidas (tab, q...). solo
    importan sus modificadores exactos y su tecla.
  * windows retira en silencio un hook que tarda en responder, algo que ocurre
    justo al encender el equipo, cuando todo compite por el procesador. el
    callback es mínimo y, además, el hook se vuelve a instalar cada pocos
    segundos para que un retiro silencioso nunca deje la app sorda.

el hilo del hook jamás toca la interfaz: cada atajo emite una señal de qt, que
llega al hilo principal encolada.
"""

import ctypes
import threading
import time
from ctypes import wintypes

from PySide6.QtCore import QObject, Signal

from src.config import shortcuts

_WH_KEYBOARD_LL = 13
_WM_KEYDOWN, _WM_KEYUP = 0x0100, 0x0101
_WM_SYSKEYDOWN, _WM_SYSKEYUP = 0x0104, 0x0105
_WM_TIMER = 0x0113
_LLKHF_INJECTED = 0x10
_KEYEVENTF_KEYUP = 0x0002

# cada cuánto se reinstala el hook para sobrevivir a un retiro silencioso
_REINSTALAR_MS = 8000
# una tecla tragada que sigue llegando antes de este plazo es repetición
# automática y no vuelve a disparar el atajo
_PLAZO_REPETICION = 1.5

_VK_TAB, _VK_ESC, _VK_SPACE, _VK_F4 = 0x09, 0x1B, 0x20, 0x73
_VK_LWIN, _VK_RWIN = 0x5B, 0x5C
# teclas modificadoras (variantes izquierda, derecha y genérica); nunca se
# tragan por sí solas, lo que importa es la tecla que se les suma
_VK_MODIFICADORES = {0x10, 0x11, 0x12, 0xA0, 0xA1, 0xA2, 0xA3, 0xA4, 0xA5}

_LRESULT = ctypes.c_ssize_t
_HOOKPROC = ctypes.WINFUNCTYPE(_LRESULT, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM)


class _KBDLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [("vkCode", wintypes.DWORD), ("scanCode", wintypes.DWORD),
                ("flags", wintypes.DWORD), ("time", wintypes.DWORD),
                ("dwExtraInfo", ctypes.c_size_t)]


_user32 = ctypes.WinDLL("user32", use_last_error=True)
_kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

_user32.SetWindowsHookExW.argtypes = [ctypes.c_int, _HOOKPROC, wintypes.HINSTANCE, wintypes.DWORD]
_user32.SetWindowsHookExW.restype = wintypes.HHOOK
_user32.UnhookWindowsHookEx.argtypes = [wintypes.HHOOK]
_user32.UnhookWindowsHookEx.restype = wintypes.BOOL
_user32.CallNextHookEx.argtypes = [wintypes.HHOOK, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM]
_user32.CallNextHookEx.restype = _LRESULT
_user32.GetAsyncKeyState.argtypes = [ctypes.c_int]
_user32.GetAsyncKeyState.restype = ctypes.c_short
_user32.GetMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT]
_user32.GetMessageW.restype = ctypes.c_int
_user32.SetTimer.argtypes = [wintypes.HWND, ctypes.c_size_t, wintypes.UINT, ctypes.c_void_p]
_user32.SetTimer.restype = ctypes.c_size_t
_user32.keybd_event.argtypes = [wintypes.BYTE, wintypes.BYTE, wintypes.DWORD, ctypes.c_size_t]
_user32.keybd_event.restype = None
_user32.VkKeyScanW.argtypes = [wintypes.WCHAR]
_user32.VkKeyScanW.restype = ctypes.c_short

_NOMBRES_MOD = ("alt", "ctrl", "shift", "win")

# teclas especiales admitidas como tecla principal de un atajo
_ESPECIALES = {
    "space": 0x20, "tab": 0x09, "esc": 0x1B, "enter": 0x0D, "home": 0x24,
    "end": 0x23, "insert": 0x2D, "delete": 0x2E, "page_up": 0x21,
    "page_down": 0x22, "left": 0x25, "up": 0x26, "right": 0x27, "down": 0x28,
    "print_screen": 0x2C,
}


def parsear(combinacion: str):
    """convierte "alt+a" en (conjunto de modificadores, código de tecla virtual).

    el código virtual no cambia con el idioma del teclado ni al tener alt
    sostenido. una combinación vacía o rara devuelve None y esa acción se
    queda sin atajo, sin romper las demás.
    """
    if not combinacion:
        return None
    mods = set()
    principal = None
    for pieza in combinacion.lower().split("+"):
        pieza = pieza.strip()
        if not pieza:
            return None
        if pieza in _NOMBRES_MOD:
            mods.add(pieza)
        elif len(pieza) == 1 and pieza.isalnum():
            # el vk de una letra o dígito es el ordinal de su mayúscula
            principal = ord(pieza.upper())
        elif len(pieza) == 1:
            # un símbolo suelto: el sistema dice qué tecla lo produce
            vk = _user32.VkKeyScanW(pieza) & 0xFF
            if vk == 0xFF:
                return None
            principal = vk
        elif pieza.startswith("f") and pieza[1:].isdigit() and 1 <= int(pieza[1:]) <= 24:
            principal = 0x70 + int(pieza[1:]) - 1
        elif pieza in _ESPECIALES:
            principal = _ESPECIALES[pieza]
        else:
            return None
    if principal is None:
        return None
    return frozenset(mods), principal


def _modificadores_actuales() -> frozenset:
    """modificadores realmente pulsados ahora, según el sistema."""
    abajo = lambda vk: bool(_user32.GetAsyncKeyState(vk) & 0x8000)  # noqa: E731
    mods = set()
    if abajo(0x12):
        mods.add("alt")
    if abajo(0x11):
        mods.add("ctrl")
    if abajo(0x10):
        mods.add("shift")
    if abajo(_VK_LWIN) or abajo(_VK_RWIN):
        mods.add("win")
    return frozenset(mods)


class Guardia:
    """pase de bloqueo de teclado; soltarlo dos veces no hace daño."""

    def __init__(self, motor):
        self._motor = motor
        self._activa = True

    def soltar(self):
        if self._activa:
            self._activa = False
            self._motor._liberar()


class _Motor:
    """el hook global y el registro de atajos, uno por proceso."""

    def __init__(self):
        self._grupos: dict[str, tuple] = {}
        self._activos: tuple = ()
        self._bloqueos = 0
        self._tragadas: dict[int, float] = {}
        self._cerrojo = threading.Lock()
        self._hilo: threading.Thread | None = None
        self._hook = None
        # la referencia al callback debe vivir tanto como el hook; si el
        # recolector la suelta, el proceso se cae al primer evento de teclado
        self._proc = _HOOKPROC(self._callback)

    # ------------------------------------------------------------------ #
    # api

    def poner_grupo(self, nombre: str, enlaces: list):
        """reemplaza los atajos de un grupo. cada enlace es (mods, vk, función)."""
        with self._cerrojo:
            self._grupos[nombre] = tuple(enlaces)
            self._activos = tuple(e for g in self._grupos.values() for e in g)
        self._asegurar_hilo()

    def quitar_grupo(self, nombre: str):
        with self._cerrojo:
            self._grupos.pop(nombre, None)
            self._activos = tuple(e for g in self._grupos.values() for e in g)

    def bloquear(self) -> Guardia:
        """mientras haya al menos un pase vivo, las combinaciones que se
        escapan al sistema (windows, alt+tab...) no llegan a ninguna parte."""
        with self._cerrojo:
            self._bloqueos += 1
        self._asegurar_hilo()
        return Guardia(self)

    def _liberar(self):
        with self._cerrojo:
            self._bloqueos = max(0, self._bloqueos - 1)

    # ------------------------------------------------------------------ #
    # hilo del hook

    def _asegurar_hilo(self):
        if self._hilo is not None and self._hilo.is_alive():
            return
        listo = threading.Event()
        self._hilo = threading.Thread(target=self._bucle, args=(listo,), daemon=True)
        self._hilo.start()
        listo.wait(2.0)

    def _instalar(self):
        return _user32.SetWindowsHookExW(_WH_KEYBOARD_LL, self._proc, None, 0)

    def _bucle(self, listo: threading.Event):
        try:
            self._hook = self._instalar()
        finally:
            listo.set()
        # el temporizador de hilo despierta el bucle para reinstalar el hook
        _user32.SetTimer(None, 0, _REINSTALAR_MS, None)
        msg = wintypes.MSG()
        while _user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            if msg.message == _WM_TIMER:
                self._reinstalar()
        if self._hook:
            _user32.UnhookWindowsHookEx(self._hook)

    def _reinstalar(self):
        """instala un hook nuevo antes de soltar el viejo, así no hay un
        instante sin escucha. si windows ya había retirado el viejo, el
        nuevo es el que sigue funcionando."""
        nuevo = self._instalar()
        if not nuevo:
            return
        viejo, self._hook = self._hook, nuevo
        if viejo:
            _user32.UnhookWindowsHookEx(viejo)

    # ------------------------------------------------------------------ #
    # el callback: cada microsegundo cuenta, nada de trabajo pesado en esta parte

    def _callback(self, n, wparam, lparam):
        if n == 0:
            try:
                kb = ctypes.cast(lparam, ctypes.POINTER(_KBDLLHOOKSTRUCT)).contents
                # lo que la propia app inyecta (el enmascarado de alt) no se toca
                if not (kb.flags & _LLKHF_INJECTED):
                    abajo = wparam in (_WM_KEYDOWN, _WM_SYSKEYDOWN)
                    if self._procesar(kb.vkCode, abajo):
                        return 1
            except Exception:
                pass
        return _user32.CallNextHookEx(None, n, wparam, lparam)

    def _procesar(self, vk: int, abajo: bool) -> bool:
        """True si la tecla se traga y no llega a ninguna aplicación."""
        if not abajo:
            # la suelta de una tecla que se tragó al pulsar también se traga,
            # para que la aplicación no vea una suelta sin su pulsación
            return self._tragadas.pop(vk, None) is not None

        if vk in _VK_MODIFICADORES:
            return False

        ahora = time.monotonic()
        bloqueando = self._bloqueos > 0

        if vk in (_VK_LWIN, _VK_RWIN):
            if bloqueando:
                self._tragadas[vk] = ahora
                return True
            return False

        mods = _modificadores_actuales()
        previa = self._tragadas.get(vk)
        repeticion = previa is not None and (ahora - previa) < _PLAZO_REPETICION

        for mods_a, vk_a, funcion in self._activos:
            if vk_a == vk and mods_a == mods:
                self._tragadas[vk] = ahora
                if not repeticion:
                    self._enmascarar(mods)
                    try:
                        funcion()
                    except Exception:
                        pass
                return True

        if bloqueando and self._escapa_al_sistema(vk, mods):
            self._tragadas[vk] = ahora
            return True
        return False

    @staticmethod
    def _escapa_al_sistema(vk: int, mods: frozenset) -> bool:
        """combinaciones que sacarían al usuario de la captura sin pasar por
        la app: windows y sus combinaciones, alt+tab, alt+esc, alt+f4,
        alt+espacio, ctrl+esc y ctrl+mayús+esc."""
        if "win" in mods:
            return True
        if "alt" in mods and vk in (_VK_TAB, _VK_ESC, _VK_F4, _VK_SPACE):
            return True
        if "ctrl" in mods and vk == _VK_ESC:
            return True
        return False

    @staticmethod
    def _enmascarar(mods: frozenset):
        """al tragarse una tecla con alt (o windows) sostenido, la aplicación
        todavía verá soltar el modificador solo y activaría su menú. una
        tecla sin asignar entre medio lo impide, igual que hacen los
        programas de atajos clásicos."""
        if "alt" in mods or "win" in mods:
            _user32.keybd_event(0xE8, 0, 0, 0)
            _user32.keybd_event(0xE8, 0, _KEYEVENTF_KEYUP, 0)


# un solo motor por proceso: hay un único teclado
motor = _Motor()


class HotkeyManager(QObject):
    # una señal por acción; la app conecta cada una con lo que corresponda
    capture_region = Signal()
    capture_fullscreen = Signal()
    capture_window = Signal()
    capture_scroll = Signal()
    zoom_mode = Signal()
    toggle_panel = Signal()

    _GRUPO = "global"

    def start(self):
        """arma la lista de atajos vigentes leyendo la configuración actual.

        después de cambiar un atajo en opciones basta con llamar restart. la
        captura funciona en todo momento, incluso sobre juegos y navegadores
        a pantalla completa.
        """
        acciones = {
            "capture_region": self.capture_region,
            "capture_fullscreen": self.capture_fullscreen,
            "capture_window": self.capture_window,
            "capture_scroll": self.capture_scroll,
            "zoom_mode": self.zoom_mode,
            "toggle_panel": self.toggle_panel,
        }
        enlaces = []
        for accion, senal in acciones.items():
            spec = parsear(shortcuts.get(accion))
            if spec:
                enlaces.append((spec[0], spec[1], senal.emit))
        motor.poner_grupo(self._GRUPO, enlaces)

    def stop(self):
        motor.quitar_grupo(self._GRUPO)

    def restart(self):
        """recarga de atajos tras un cambio en opciones."""
        self.stop()
        self.start()
