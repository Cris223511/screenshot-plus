"""aviso de descarte que comparten el editor de captura y la pizarra.

antes de tirar lo dibujado se pregunta, con una casilla para no volver a
preguntar. el ajuste es uno solo para los dos editores y se vuelve a
activar desde las opciones.
"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QCheckBox, QMessageBox

from src.config.settings import settings
from src.i18n.translator import t


def confirmar_descarte(hay_dibujos: bool) -> bool:
    """devuelve True si se puede salir y descartar lo dibujado."""
    if not hay_dibujos or not settings.get("confirm_discard_board", True):
        return True
    aviso = QMessageBox()
    aviso.setWindowTitle(t("zoom.discard_title"))
    aviso.setText(t("zoom.discard_q"))
    aviso.setIcon(QMessageBox.Warning)
    # los editores son siempre-adelante; sin esta bandera el aviso nacería
    # detrás y la aplicación parecería trabada
    aviso.setWindowFlag(Qt.WindowStaysOnTopHint, True)
    descartar = aviso.addButton(t("zoom.discard_yes"), QMessageBox.DestructiveRole)
    aviso.addButton(t("tool.cancel"), QMessageBox.RejectRole)
    casilla = QCheckBox(t("zoom.discard_dontask"))
    aviso.setCheckBox(casilla)
    aviso.exec()
    if casilla.isChecked():
        settings.set("confirm_discard_board", False)
    return aviso.clickedButton() is descartar
