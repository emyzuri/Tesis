import re
import unicodedata

from django.core.exceptions import ValidationError
from django.db.models import Q

CIUDADES_ECUADOR = (
    'Ambato',
    'Azogues',
    'Babahoyo',
    'Cayambe',
    'Cuenca',
    'Durán',
    'Esmeraldas',
    'Francisco de Orellana',
    'Guayaquil',
    'Guaranda',
    'Huaquillas',
    'Ibarra',
    'Latacunga',
    'Loja',
    'Macas',
    'Machala',
    'Manta',
    'Milagro',
    'Nueva Loja',
    'Otavalo',
    'Pasaje',
    'Portoviejo',
    'Puerto Baquerizo Moreno',
    'Puyo',
    'Quevedo',
    'Quito',
    'Riobamba',
    'Salinas',
    'Sangolquí',
    'Santa Elena',
    'Santo Domingo',
    'Tena',
    'Tulcán',
    'Zamora',
)

OPCIONES_CIUDAD = [(ciudad, ciudad) for ciudad in CIUDADES_ECUADOR]


def ciudad_ecuador(campo='ciudad'):
    return Q(**{campo: ''}) | Q(**{f'{campo}__in': CIUDADES_ECUADOR})


def telefono_ecuador(campo='telefono'):
    # La base conserva teléfonos ya guardados. Los formularios exigen 10 dígitos.
    return Q(**{campo: ''}) | Q(**{f'{campo}__regex': r'^[0-9]{7,10}$'})


ISO_ECUADOR = 'EC'


def es_ecuador(pais):
    if pais is None:
        return False
    return getattr(pais, 'codigo_iso', '') == ISO_ECUADOR


def validar_ruc(valor, pais=None):
    """Ecuador: 13 dígitos. Otros países: identificador fiscal 4 a 40 caracteres."""
    texto = (valor or '').strip()
    if es_ecuador(pais) or pais is None:
        if not re.fullmatch(r'\d{13}', texto):
            raise ValidationError('El RUC de Ecuador debe tener 13 números.')
        return texto
    if not texto:
        raise ValidationError('Escribe el identificador fiscal.')
    if not (4 <= len(texto) <= 40):
        raise ValidationError('El identificador fiscal debe tener entre 4 y 40 caracteres.')
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9 .\\/-]*', texto):
        raise ValidationError('Usa letras, números, espacios, punto, guion o barra.')
    return texto


def validar_identificacion_fiscal(valor, pais, obligatorio=True):
    texto = (valor or '').strip()
    if not texto:
        if obligatorio:
            raise ValidationError('Escribe el RUC o el identificador fiscal.')
        return ''
    return validar_ruc(texto, pais=pais)


def validar_telefono(valor, pais=None):
    if not valor:
        return
    if pais is not None and not es_ecuador(pais):
        if not (6 <= len(valor) <= 30):
            raise ValidationError('El teléfono internacional debe tener entre 6 y 30 caracteres.')
        if not re.fullmatch(r'[0-9+(). \-]+', valor):
            raise ValidationError('El teléfono solo admite números, espacios, +, guion o paréntesis.')
        return
    if not re.fullmatch(r'\d{10}', valor):
        raise ValidationError('El teléfono de Ecuador debe tener 10 números, sin letras.')


def normalizar_nombre(valor):
    """Minúsculas y sin tildes, para comparar nombres ya registrados."""
    texto = unicodedata.normalize('NFD', (valor or '').strip().casefold())
    return ''.join(c for c in texto if unicodedata.category(c) != 'Mn')


def existe_nombre(modelo, nombre, pk=None, campo='nombre'):
    clave = normalizar_nombre(nombre)
    if not clave:
        return False
    qs = modelo.objects.all()
    if pk:
        qs = qs.exclude(pk=pk)
    for actual in qs.values_list(campo, flat=True):
        if normalizar_nombre(actual) == clave:
            return True
    return False
