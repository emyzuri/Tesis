"""Catálogo geográfico: Ecuador, Estados Unidos y China (país → división → ciudad)."""

PROVINCIAS_ECUADOR = (
    'Azuay',
    'Bolívar',
    'Cañar',
    'Carchi',
    'Chimborazo',
    'Cotopaxi',
    'El Oro',
    'Esmeraldas',
    'Galápagos',
    'Guayas',
    'Imbabura',
    'Loja',
    'Los Ríos',
    'Manabí',
    'Morona Santiago',
    'Napo',
    'Orellana',
    'Pastaza',
    'Pichincha',
    'Santa Elena',
    'Santo Domingo de los Tsáchilas',
    'Sucumbíos',
    'Tungurahua',
    'Zamora Chinchipe',
)

CIUDADES_ECUADOR = (
    ('Ambato', 'Tungurahua'),
    ('Azogues', 'Cañar'),
    ('Babahoyo', 'Los Ríos'),
    ('Cayambe', 'Pichincha'),
    ('Cuenca', 'Azuay'),
    ('Durán', 'Guayas'),
    ('Esmeraldas', 'Esmeraldas'),
    ('Francisco de Orellana', 'Orellana'),
    ('Guayaquil', 'Guayas'),
    ('Guaranda', 'Bolívar'),
    ('Huaquillas', 'El Oro'),
    ('Ibarra', 'Imbabura'),
    ('Latacunga', 'Cotopaxi'),
    ('Loja', 'Loja'),
    ('Macas', 'Morona Santiago'),
    ('Machala', 'El Oro'),
    ('Manta', 'Manabí'),
    ('Milagro', 'Guayas'),
    ('Nueva Loja', 'Sucumbíos'),
    ('Otavalo', 'Imbabura'),
    ('Pasaje', 'El Oro'),
    ('Portoviejo', 'Manabí'),
    ('Puerto Baquerizo Moreno', 'Galápagos'),
    ('Puyo', 'Pastaza'),
    ('Quevedo', 'Los Ríos'),
    ('Quito', 'Pichincha'),
    ('Riobamba', 'Chimborazo'),
    ('Salinas', 'Santa Elena'),
    ('Sangolquí', 'Pichincha'),
    ('Santa Elena', 'Santa Elena'),
    ('Santo Domingo', 'Santo Domingo de los Tsáchilas'),
    ('Tena', 'Napo'),
    ('Tulcán', 'Carchi'),
    ('Zamora', 'Zamora Chinchipe'),
)


def _modelos(apps=None):
    if apps:
        return (
            apps.get_model('catalogos', 'Pais'),
            apps.get_model('catalogos', 'Division'),
            apps.get_model('catalogos', 'Ciudad'),
        )
    from catalogos.models import Ciudad, Division, Pais
    return Pais, Division, Ciudad


def sembrar_ecuador(apps=None):
    """Crea Ecuador, sus 24 provincias y las ciudades que usa el sistema."""
    Pais, Division, Ciudad = _modelos(apps)
    pais, _ = Pais.objects.get_or_create(
        codigo_iso='EC',
        defaults={'nombre_pais': 'Ecuador'},
    )
    if pais.nombre_pais != 'Ecuador':
        pais.nombre_pais = 'Ecuador'
        pais.save(update_fields=['nombre_pais'])

    divisiones = {}
    for nombre in PROVINCIAS_ECUADOR:
        division, _ = Division.objects.get_or_create(
            pais=pais,
            nombre_division=nombre,
            defaults={'tipo_division': 'PROVINCIA'},
        )
        divisiones[nombre] = division

    for nombre_ciudad, nombre_division in CIUDADES_ECUADOR:
        Ciudad.objects.get_or_create(
            division=divisiones[nombre_division],
            nombre_ciudad=nombre_ciudad,
        )
    return pais


ESTADOS_USA = (
    'Alabama', 'Alaska', 'Arizona', 'Arkansas', 'California', 'Colorado',
    'Connecticut', 'Delaware', 'Florida', 'Georgia', 'Hawaii', 'Idaho',
    'Illinois', 'Indiana', 'Iowa', 'Kansas', 'Kentucky', 'Louisiana',
    'Maine', 'Maryland', 'Massachusetts', 'Michigan', 'Minnesota',
    'Mississippi', 'Missouri', 'Montana', 'Nebraska', 'Nevada',
    'New Hampshire', 'New Jersey', 'New Mexico', 'New York',
    'North Carolina', 'North Dakota', 'Ohio', 'Oklahoma', 'Oregon',
    'Pennsylvania', 'Rhode Island', 'South Carolina', 'South Dakota',
    'Tennessee', 'Texas', 'Utah', 'Vermont', 'Virginia', 'Washington',
    'West Virginia', 'Wisconsin', 'Wyoming', 'District of Columbia',
)

CIUDADES_USA = (
    ('Atlanta', 'Georgia'),
    ('Austin', 'Texas'),
    ('Boston', 'Massachusetts'),
    ('Chicago', 'Illinois'),
    ('Dallas', 'Texas'),
    ('Denver', 'Colorado'),
    ('Houston', 'Texas'),
    ('Las Vegas', 'Nevada'),
    ('Los Angeles', 'California'),
    ('Miami', 'Florida'),
    ('New York', 'New York'),
    ('Philadelphia', 'Pennsylvania'),
    ('Phoenix', 'Arizona'),
    ('Portland', 'Oregon'),
    ('San Diego', 'California'),
    ('San Francisco', 'California'),
    ('Seattle', 'Washington'),
    ('Washington', 'District of Columbia'),
)

DIVISIONES_CHINA = (
    ('Anhui', 'PROVINCIA'),
    ('Beijing', 'REGION'),
    ('Chongqing', 'REGION'),
    ('Fujian', 'PROVINCIA'),
    ('Guangdong', 'PROVINCIA'),
    ('Guangxi', 'REGION'),
    ('Guizhou', 'PROVINCIA'),
    ('Hainan', 'PROVINCIA'),
    ('Hebei', 'PROVINCIA'),
    ('Heilongjiang', 'PROVINCIA'),
    ('Henan', 'PROVINCIA'),
    ('Hubei', 'PROVINCIA'),
    ('Hunan', 'PROVINCIA'),
    ('Jiangsu', 'PROVINCIA'),
    ('Jiangxi', 'PROVINCIA'),
    ('Jilin', 'PROVINCIA'),
    ('Liaoning', 'PROVINCIA'),
    ('Shaanxi', 'PROVINCIA'),
    ('Shandong', 'PROVINCIA'),
    ('Shanghai', 'REGION'),
    ('Shanxi', 'PROVINCIA'),
    ('Sichuan', 'PROVINCIA'),
    ('Tianjin', 'REGION'),
    ('Yunnan', 'PROVINCIA'),
    ('Zhejiang', 'PROVINCIA'),
)

CIUDADES_CHINA = (
    ('Beijing', 'Beijing'),
    ('Chengdu', 'Sichuan'),
    ('Chongqing', 'Chongqing'),
    ('Dongguan', 'Guangdong'),
    ('Guangzhou', 'Guangdong'),
    ('Hangzhou', 'Zhejiang'),
    ('Nanjing', 'Jiangsu'),
    ('Qingdao', 'Shandong'),
    ('Shanghai', 'Shanghai'),
    ('Shenzhen', 'Guangdong'),
    ('Suzhou', 'Jiangsu'),
    ('Tianjin', 'Tianjin'),
    ('Wuhan', 'Hubei'),
    ("Xi'an", 'Shaanxi'),
)


def _sembrar_pais(Pais, codigo, nombre):
    pais, _ = Pais.objects.get_or_create(
        codigo_iso=codigo,
        defaults={'nombre_pais': nombre},
    )
    if pais.nombre_pais != nombre:
        pais.nombre_pais = nombre
        pais.save(update_fields=['nombre_pais'])
    return pais


def sembrar_estados_unidos(apps=None):
    Pais, Division, Ciudad = _modelos(apps)
    pais = _sembrar_pais(Pais, 'US', 'Estados Unidos')
    divisiones = {}
    for nombre in ESTADOS_USA:
        division, _ = Division.objects.get_or_create(
            pais=pais,
            nombre_division=nombre,
            defaults={'tipo_division': 'ESTADO'},
        )
        if division.tipo_division != 'ESTADO':
            division.tipo_division = 'ESTADO'
            division.save(update_fields=['tipo_division'])
        divisiones[nombre] = division
    for nombre_ciudad, nombre_division in CIUDADES_USA:
        Ciudad.objects.get_or_create(
            division=divisiones[nombre_division],
            nombre_ciudad=nombre_ciudad,
        )
    return pais


def sembrar_china(apps=None):
    Pais, Division, Ciudad = _modelos(apps)
    pais = _sembrar_pais(Pais, 'CN', 'China')
    divisiones = {}
    for nombre, tipo in DIVISIONES_CHINA:
        division, _ = Division.objects.get_or_create(
            pais=pais,
            nombre_division=nombre,
            defaults={'tipo_division': tipo},
        )
        divisiones[nombre] = division
    for nombre_ciudad, nombre_division in CIUDADES_CHINA:
        Ciudad.objects.get_or_create(
            division=divisiones[nombre_division],
            nombre_ciudad=nombre_ciudad,
        )
    return pais


def sembrar_geografia(apps=None):
    sembrar_ecuador(apps)
    sembrar_estados_unidos(apps)
    sembrar_china(apps)


def mapa_geografia():
    from catalogos.models import Ciudad, Division, Pais

    paises = [
        {
            'id': pais.pk,
            'nombre': pais.nombre_pais,
            'iso': pais.codigo_iso,
        }
        for pais in Pais.objects.order_by('nombre_pais')
    ]
    divisiones = {}
    for division in Division.objects.select_related('pais').order_by('nombre_division'):
        divisiones.setdefault(str(division.pais_id), []).append({
            'id': division.pk,
            'nombre': division.nombre_division,
            'tipo': division.tipo_division,
        })
    ciudades = {}
    for ciudad in Ciudad.objects.order_by('nombre_ciudad'):
        ciudades.setdefault(str(ciudad.division_id), []).append({
            'id': ciudad.pk,
            'nombre': ciudad.nombre_ciudad,
        })
    return {'paises': paises, 'divisiones': divisiones, 'ciudades': ciudades}
