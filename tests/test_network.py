"""consultas a github con certificados de respaldo."""

import ssl
import urllib.error

import pytest

from src.utils import network


class _Respuesta:
    status = 200


def test_usa_los_certificados_del_sistema_si_funcionan(monkeypatch):
    llamadas = []

    def falso(peticion, timeout=None, context=None):
        llamadas.append(context)
        return _Respuesta()

    monkeypatch.setattr(network.urllib.request, "urlopen", falso)
    assert network.abrir("https://api.github.com").status == 200
    assert llamadas == [None]


def test_reintenta_con_certifi_si_el_sistema_no_reconoce_el_certificado(monkeypatch):
    llamadas = []

    def falso(peticion, timeout=None, context=None):
        llamadas.append(context)
        if context is None:
            raise urllib.error.URLError(ssl.SSLCertVerificationError("unable to get issuer certificate"))
        return _Respuesta()

    monkeypatch.setattr(network.urllib.request, "urlopen", falso)
    assert network.abrir("https://api.github.com").status == 200
    assert llamadas[0] is None and isinstance(llamadas[1], ssl.SSLContext)


def test_otros_errores_de_red_no_se_reintentan(monkeypatch):
    def falso(peticion, timeout=None, context=None):
        raise urllib.error.URLError(OSError("sin conexión"))

    monkeypatch.setattr(network.urllib.request, "urlopen", falso)
    with pytest.raises(urllib.error.URLError):
        network.abrir("https://api.github.com")
