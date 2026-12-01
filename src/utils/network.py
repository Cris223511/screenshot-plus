"""peticiones de red con verificación de certificados que no depende del equipo.

en windows, python solo reconoce los certificados raíz que el sistema ya tiene
cargados. windows descarga los que faltan cuando un navegador o curl los
necesita, pero python no dispara esa descarga, así que en algunos equipos la
conexión con github falla con "unable to get issuer certificate" aunque haya
internet. por eso, si la verificación con el almacén del sistema falla, se
repite la petición con el paquete de certificados que trae certifi.
"""

import ssl
import urllib.error
import urllib.request

import certifi

_AGENTE = "screenshot-plus"


def abrir(url: str, timeout: float = 10):
    """abre una url https y devuelve la respuesta, lista para leer o usar
    con `with`. primero se prueba con los certificados del sistema y, solo si
    esa verificación falla, con los de certifi."""
    peticion = urllib.request.Request(url, headers={"User-Agent": _AGENTE})
    try:
        return urllib.request.urlopen(peticion, timeout=timeout)
    except urllib.error.URLError as error:
        if not isinstance(error.reason, ssl.SSLCertVerificationError):
            raise
    contexto = ssl.create_default_context(cafile=certifi.where())
    return urllib.request.urlopen(peticion, timeout=timeout, context=contexto)
