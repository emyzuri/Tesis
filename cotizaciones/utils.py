import base64
import hashlib
import hmac

from cryptography.fernet import Fernet, InvalidToken
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured


def _fernet():
    key = settings.FERNET_KEY
    if not key:
        raise ImproperlyConfigured('FERNET_KEY debe configurarse para cifrar datos de clientes.')
    try:
        return Fernet(key.encode())
    except (TypeError, ValueError) as exc:
        raise ImproperlyConfigured('FERNET_KEY no es una clave Fernet válida.') from exc


def cifrar(valor):
    return _fernet().encrypt(valor.encode()).decode()


def descifrar(valor):
    try:
        return _fernet().decrypt(valor.encode()).decode()
    except InvalidToken as exc:
        raise ValueError('El dato cifrado no se pudo descifrar con la FERNET_KEY configurada.') from exc


def huella_ruc(valor):
    if not valor:
        return ''

    _fernet()
    fernet_key = base64.urlsafe_b64decode(settings.FERNET_KEY.encode())
    fingerprint_key = hashlib.sha256(
        b'cotizaciones-ruc-fingerprint-v1:' + fernet_key
    ).digest()
    return hmac.new(
        fingerprint_key,
        valor.strip().encode(),
        hashlib.sha256,
    ).hexdigest()