import json
import re
import unicodedata

from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from langchain_openai import ChatOpenAI

from catalogos.models import Item, Proveedor
from catalogos.historial import activos, items_vigentes
from core.validaciones import normalizar_nombre

RUIDO = {
    normalizar_nombre(p)
    for p in (
        'el', 'la', 'los', 'las', 'un', 'una', 'unos', 'unas', 'de', 'del', 'al', 'a',
        'que', 'por', 'para', 'con', 'en', 'y', 'o', 'u', 'me', 'mi', 'mis', 'hay',
        'tiene', 'tienes', 'tienen', 'tenemos', 'cual', 'cuales', 'mostrar', 'muestra',
        'muestrame', 'lista', 'listar', 'listame', 'quiero', 'saber', 'ver', 'dame',
        'busca', 'buscar', 'consulta', 'favor', 'porfa', 'porfavor', 'precio', 'precios',
        'costo', 'costos', 'cotizar', 'cotizacion', 'registrado', 'registrada',
        'registrados', 'registradas', 'todos', 'todas', 'todo', 'toda', 'cuantos',
        'cuantas', 'cuanto', 'cuanta', 'sobre', 'como', 'esta', 'este', 'ese', 'eso',
        'son', 'marca', 'marcas', 'modelo', 'modelos', 'proveedor', 'proveedores',
        'producto', 'productos', 'item', 'items', 'stock', 'bodega', 'catalogo',
        'disponible', 'disponibles', 'unidad', 'unidades', 'existe', 'existen',
        'algun', 'alguna', 'algunos', 'algunas', 'nombre', 'nombres', 'sistema',
        'cuesta', 'valen', 'vale', 'valor', 'dime', 'informacion', 'info', 'cotiza',
        'es', 'ser', 'puedes', 'puede', 'podrias', 'necesito', 'busco', 'encuentra',
        'encontrarme', 'indicame', 'digame', 'ahora', 'hoy', 'frecanval',
    )
}

PALABRAS_ITEM = (
    'modelo', 'marca', 'producto', 'item', 'precio', 'costo', 'stock', 'bodega',
    'catalogo', 'cuesta', 'vale', 'valor', 'disponible',
)


def _normalizar(texto):
    plano = unicodedata.normalize('NFD', (texto or '').casefold())
    return ''.join(c for c in plano if unicodedata.category(c) != 'Mn')


def _numero_pedido(norm):
    pedido = re.search(
        r'\b(?:muestra|muestrame|ver|lista|listame|dame)\s+(\d{1,3})\b',
        norm,
    )
    if not pedido:
        pedido = re.search(
            r'\b(\d{1,3})\s+(?:proveedores|productos|items|marcas|modelos|resultados)\b',
            norm,
        )
    return pedido.group(1) if pedido else None


def _terminos(mensaje):
    norm = _normalizar(mensaje)
    omitir = _numero_pedido(norm)
    palabras = re.findall(r'[a-z0-9]+', norm)
    terminos = []
    for palabra in palabras:
        if omitir and palabra == omitir:
            omitir = None
            continue
        if palabra not in RUIDO and len(palabra) > 1:
            terminos.append(palabra)
    return terminos


def _intent(norm):
    if 'proveedor' in norm:
        return 'proveedores'
    if 'modelo' in norm and 'marca' not in norm:
        return 'modelos'
    if 'marca' in norm and 'modelo' not in norm:
        return 'marcas'
    if any(k in norm for k in PALABRAS_ITEM):
        return 'items'
    return None


def _limite(mensaje, total):
    if total <= 0:
        return 0
    norm = _normalizar(mensaje)
    if any(p in norm.split() for p in ('todos', 'todas', 'completo', 'completos')):
        return total
    pedido = _numero_pedido(norm)
    if pedido:
        return max(1, min(int(pedido), total))
    return min(10, total)


def _aviso(total, mostrados, que):
    if total == 0:
        return f'No hay {que} registrados en el catálogo.'
    if mostrados >= total:
        return f'Hay {total} {que} registrados. Te muestro los {total}.'
    return (
        f'Hay {total} {que} registrados. Te muestro {mostrados}. '
        f'Si quieres ver más, escribe cuántos. Por ejemplo: muéstrame 20 {que}.'
    )


def _tabla_proveedores(mensaje, terminos=None):
    filas = []
    for proveedor in activos(Proveedor).order_by('nombre_proveedor'):
        ciudad = proveedor.ciudad.nombre_ciudad if proveedor.ciudad_id else ''
        blob = normalizar_nombre(f'{proveedor.nombre_proveedor} {ciudad}')
        if terminos and not _coincide(blob, blob, terminos):
            continue
        filas.append([
            proveedor.nombre_proveedor,
            ciudad or '—',
            proveedor.telefono_proveedor or '—',
        ])
    total = len(filas)
    n = _limite(mensaje, total)
    if total == 0 and terminos:
        return {
            'respuesta': 'Ese proveedor no está registrado en el catálogo.',
            'tabla': None,
        }
    if terminos:
        texto = f'Encontré {total} proveedores. Te muestro {n}.'
        if n < total:
            texto += ' Si quieres ver más, escribe cuántos.'
    else:
        texto = _aviso(total, n, 'proveedores')
    return {
        'respuesta': texto,
        'tabla': {
            'columnas': ['Proveedor', 'Ciudad', 'Teléfono'],
            'filas': filas[:n],
        },
    }


def _tabla_marcas(mensaje):
    conteo = {}
    for marca in items_vigentes().exclude(modelo__isnull=True).values_list(
        'modelo__marca__nombre', flat=True,
    ):
        conteo[marca] = conteo.get(marca, 0) + 1
    filas = [[marca, str(total)] for marca, total in sorted(conteo.items(), key=lambda par: par[0].casefold())]
    n = _limite(mensaje, len(filas))
    return {
        'respuesta': _aviso(len(filas), n, 'marcas'),
        'tabla': {'columnas': ['Marca', 'Ítems'], 'filas': filas[:n]},
    }


def _tabla_modelos(mensaje):
    filas = []
    for item in items_vigentes().exclude(modelo__isnull=True).select_related(
        'modelo__marca',
    ).order_by('modelo__nombre', 'nombre_item'):
        filas.append([item.modelo_item, item.nombre_item, item.marca_item or '—'])
    n = _limite(mensaje, len(filas))
    return {
        'respuesta': _aviso(len(filas), n, 'modelos'),
        'tabla': {'columnas': ['Modelo', 'Ítem', 'Marca'], 'filas': filas[:n]},
    }


def _coincide(blob, nucleo, terminos):
    if not terminos:
        return True
    if all(t in blob for t in terminos):
        return True
    return any(t in nucleo for t in terminos if len(t) >= 3)


def _blob_item(item):
    return normalizar_nombre(' '.join((
        item.nombre_item,
        item.descripcion_item,
        item.marca_item,
        item.modelo_item,
        item.proveedor.nombre_proveedor if item.proveedor_id else '',
        item.categoria.nombre if item.categoria_id else '',
    )))


def _nucleo_item(item):
    return normalizar_nombre(' '.join((
        item.nombre_item,
        item.marca_item,
        item.modelo_item,
    )))


def _fila_item(item):
    return [
        item.nombre_item,
        item.marca_item or '—',
        item.modelo_item or '—',
        str(item.stock_item),
        f'${item.costo_item}',
        item.proveedor.nombre_proveedor if item.proveedor_id else '—',
    ]


def _tabla_items(mensaje, terminos):
    estrictos = []
    amplios = []
    items = items_vigentes().select_related(
        'proveedor', 'categoria', 'modelo__marca', 'unidad',
    ).order_by('nombre_item')
    for item in items:
        blob = _blob_item(item)
        nucleo = _nucleo_item(item)
        fila = _fila_item(item)
        if not terminos:
            estrictos.append(fila)
            continue
        if all(t in blob for t in terminos):
            estrictos.append(fila)
        elif any(t in nucleo for t in terminos if len(t) >= 3):
            amplios.append(fila)
    encontrados = estrictos or amplios
    if terminos and not encontrados:
        return {
            'respuesta': (
                'Ese modelo, esa marca o ese producto no está registrado en el catálogo.'
            ),
            'tabla': None,
        }
    n = _limite(mensaje, len(encontrados))
    if terminos:
        texto = f'Encontré {len(encontrados)} ítems. Te muestro {n}.'
        if n < len(encontrados):
            texto += ' Si quieres ver más, escribe cuántos.'
    else:
        texto = _aviso(len(encontrados), n, 'ítems')
    return {
        'respuesta': texto,
        'tabla': {
            'columnas': ['Ítem', 'Marca', 'Modelo', 'Stock', 'Costo', 'Proveedor'],
            'filas': encontrados[:n],
        },
    }


def consultar_catalogo(mensaje):
    norm = _normalizar(mensaje)
    intent = _intent(norm)
    terminos = _terminos(mensaje)
    if intent == 'proveedores':
        return _tabla_proveedores(mensaje, terminos)
    if intent == 'marcas' and not terminos:
        return _tabla_marcas(mensaje)
    if intent == 'modelos' and not terminos:
        return _tabla_modelos(mensaje)
    if intent == 'items' or terminos:
        resultado = _tabla_items(mensaje, terminos)
        if resultado.get('tabla') or intent == 'items' or not terminos:
            return resultado
        prov = _tabla_proveedores(mensaje, terminos)
        if prov.get('tabla'):
            return prov
        return resultado
    return None


def _base_conocimiento():
    total_proveedores = activos(Proveedor).count()
    nombres = ', '.join(
        activos(Proveedor).order_by('nombre_proveedor').values_list('nombre_proveedor', flat=True)
    )
    lineas = [
        f'TOTAL_PROVEEDORES={total_proveedores}.',
        f'TOTAL_ITEMS={items_vigentes().count()}.',
        f'Proveedores registrados: {nombres}.',
    ]
    items = items_vigentes().select_related(
        'proveedor', 'categoria', 'modelo__marca', 'unidad',
    ).order_by('nombre_item')
    for item in items:
        categoria = item.categoria.nombre if item.categoria_id else 'Sin categoría'
        proveedor = item.proveedor.nombre_proveedor if item.proveedor_id else 'Sin proveedor'
        lineas.append(
            f"- Producto: {item.nombre_item} | Marca: {item.marca_item or 'Sin marca'} | "
            f"Modelo: {item.modelo_item or 'Sin modelo'} | Categoría: {categoria} | "
            f"Stock: {item.stock_item} | Costo: ${item.costo_item} | Proveedor: {proveedor}"
        )
    return '\n'.join(lineas)


@login_required
def preguntar_ia(request):
    try:
        data = json.loads(request.body)
        mensaje_usuario = data.get('mensaje', '')
        directo = consultar_catalogo(mensaje_usuario)
        if directo is not None:
            return JsonResponse(directo)

        prompt = (
            "Eres el asistente virtual de preventa de Frecanval Cía. Ltda. "
            "Responde en español, breve y concreto. "
            "Usa únicamente la base de conocimiento. "
            "Si la pregunta nombra un producto, una marca o un modelo, busca coincidencias "
            "parciales en las líneas Producto, Marca y Modelo (por ejemplo «cámara» debe "
            "encontrar «Camara Domo»). Lista las coincidencias con stock y costo. "
            "Si no hay coincidencia, di que no está registrado. "
            "No inventes precios, marcas, modelos ni cantidades. "
            "Si enumeras proveedores o productos, di primero el total exacto de "
            "TOTAL_PROVEEDORES o TOTAL_ITEMS y no lo reduzcas. "
            f"Base de conocimiento:\n{_base_conocimiento()}\n"
            f"Pregunta del usuario: {mensaje_usuario}"
        )
        llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
        respuesta_ia = llm.invoke(prompt)
        return JsonResponse({'respuesta': respuesta_ia.content, 'tabla': None})

    except Exception as e:
        print(f"Error en preguntar_ia: {e}")
        return JsonResponse(
            {
                "respuesta": (
                    "Lo siento, ocurrió un error al procesar tu consulta. "
                    "Intenta nuevamente en unos momentos."
                )
            },
            status=500,
        )
