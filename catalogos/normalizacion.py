from catalogos.models import Marca, Modelo, UnidadMedida


def asegurar_unidad(codigo, nombre=None):
    codigo = (codigo or 'u.').strip() or 'u.'
    unidad = UnidadMedida.objects.filter(codigo__iexact=codigo).first()
    if unidad:
        return unidad
    return UnidadMedida.objects.create(codigo=codigo, nombre=(nombre or codigo))


def asegurar_modelo(marca_nombre, modelo_nombre):
    marca_nombre = (marca_nombre or '').strip()
    modelo_nombre = (modelo_nombre or '').strip()
    if not marca_nombre and not modelo_nombre:
        return None
    if not marca_nombre:
        marca_nombre = 'Sin marca'
    if not modelo_nombre:
        modelo_nombre = 'Genérico'
    marca = Marca.objects.filter(nombre__iexact=marca_nombre).first()
    if marca is None:
        marca = Marca.objects.create(nombre=marca_nombre)
    modelo = Modelo.objects.filter(marca=marca, nombre__iexact=modelo_nombre).first()
    if modelo is None:
        modelo = Modelo.objects.create(marca=marca, nombre=modelo_nombre)
    return modelo
