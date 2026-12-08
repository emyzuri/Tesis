"""
Genera el manual técnico en z90_documentos/Manual_Tecnico_FRECANVAL.docx.
Rellena lo disponible del proyecto FRECANVAL y deja en blanco lo que
aún no está documentado.
"""
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'z90_documentos' / 'Manual_Tecnico_FRECANVAL.docx'


def set_run(run, *, bold=False, size=11, center=False):
    run.bold = bold
    run.font.size = Pt(size)
    run.font.name = 'Times New Roman'
    r = run._element
    rPr = r.get_or_add_rPr()
    rFonts = rPr.get_or_add_rFonts()
    rFonts.set(qn('w:ascii'), 'Times New Roman')
    rFonts.set(qn('w:hAnsi'), 'Times New Roman')


def add_p(doc, text='', *, bold=False, size=11, align='left', space_after=6, space_before=0):
    p = doc.add_paragraph()
    if align == 'center':
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    elif align == 'justify':
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    elif align == 'right':
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    pf = p.paragraph_format
    pf.space_after = Pt(space_after)
    pf.space_before = Pt(space_before)
    pf.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
    if text:
        run = p.add_run(text)
        set_run(run, bold=bold, size=size)
    return p


def add_heading_custom(doc, text, level):
    """Encabezados con estilo Heading N + Times New Roman."""
    p = doc.add_heading(text, level=level)
    for run in p.runs:
        set_run(run, bold=True, size={1: 14, 2: 13, 3: 12, 4: 11}.get(level, 11))
        run.font.color.rgb = RGBColor(0, 0, 0)
    return p


def add_blank(doc, note='[Pendiente de completar]'):
    add_p(doc, note, size=10, align='justify', space_after=8)


def add_bullets(doc, items):
    for item in items:
        p = doc.add_paragraph(style='List Bullet')
        p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
        run = p.add_run(item)
        set_run(run, size=11)


def add_table(doc, headers, rows, caption=None):
    if caption:
        add_p(doc, caption, bold=True, size=10, align='center', space_before=8, space_after=4)
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.style = 'Table Grid'
    hdr = table.rows[0].cells
    for i, h in enumerate(headers):
        hdr[i].text = ''
        run = hdr[i].paragraphs[0].add_run(h)
        set_run(run, bold=True, size=9)
    for r_i, row in enumerate(rows):
        cells = table.rows[r_i + 1].cells
        for c_i, val in enumerate(row):
            cells[c_i].text = ''
            run = cells[c_i].paragraphs[0].add_run(str(val))
            set_run(run, size=9)
    add_p(doc, 'Realizado por: [Autores], 2026.', size=9, space_before=4, space_after=10)
    return table


def build():
    doc = Document()
    section = doc.sections[0]
    section.top_margin = Cm(2.5)
    section.bottom_margin = Cm(2.5)
    section.left_margin = Cm(3)
    section.right_margin = Cm(2.5)

    # -------- PORTADA --------
    add_p(doc, 'ESCUELA SUPERIOR POLITÉCNICA DE CHIMBORAZO', bold=True, size=12, align='center', space_after=2)
    add_p(doc, 'FACULTAD DE INFORMÁTICA Y ELECTRÓNICA', bold=True, size=12, align='center', space_after=2)
    add_p(doc, 'CARRERA SOFTWARE', bold=True, size=12, align='center', space_after=18)
    add_p(
        doc,
        'MANUAL TÉCNICO DEL SISTEMA WEB PARA LA GESTIÓN DE COTIZACIONES, CATÁLOGO Y ASISTENTE DE PREVENTA DE FRECANVAL CÍA. LTDA.',
        bold=True,
        size=12,
        align='center',
        space_after=18,
    )
    add_p(doc, 'AUTORES:', bold=True, size=11, align='center', space_after=4)
    add_p(doc, '[NOMBRE COMPLETO AUTOR 1]', bold=True, size=11, align='center', space_after=2)
    add_p(doc, '[NOMBRE COMPLETO AUTOR 2]', bold=True, size=11, align='center', space_after=18)
    add_p(doc, 'Riobamba – Ecuador', bold=True, size=11, align='center', space_after=2)
    add_p(doc, 'Año 2026', bold=True, size=11, align='center', space_after=24)
    add_p(doc, '© 2026, [Autor 1] y [Autor 2]', size=10, align='justify', space_after=6)
    add_p(
        doc,
        'Se autoriza la reproducción total o parcial, con fines académicos, por cualquier medio o procedimiento, '
        'incluyendo la cita bibliográfica del documento, siempre y cuando se reconozca el Derecho de Autor.',
        size=10,
        align='justify',
        space_after=18,
    )

    # -------- ÍNDICES --------
    add_heading_custom(doc, 'ÍNDICE DE CONTENIDO', 1)
    add_blank(doc, '[Se registran todos los títulos que se encuentran después de esta sección]')
    add_blank(doc, '[Los títulos deben estar alineados verticalmente entre sí y el formato debe estar acorde al nivel como indica la normativa]')

    add_heading_custom(doc, 'ÍNDICE DE TABLAS', 1)
    add_blank(doc, 'Registre el índice de tablas')

    add_heading_custom(doc, 'ÍNDICE DE ILUSTRACIONES', 1)
    add_blank(doc, 'Registre el índice de ilustraciones')

    # -------- METODOLOGÍA (breve) --------
    add_heading_custom(doc, 'Descripción de la Metodología de Trabajo', 1)
    add_p(
        doc,
        'El desarrollo del sistema FRECANVAL se orientó bajo un enfoque iterativo e incremental, alineado con prácticas '
        'ágiles (Scrum): backlog de producto, sprints, entregables parciales y retrospectivas. Cada incremento priorizó '
        'valor de negocio (cotización digital, catálogo unificado, PDF comercial, tablero gerencial y asistente de preventa).',
        align='justify',
    )

    # -------- INTRODUCCIÓN --------
    add_heading_custom(doc, 'INTRODUCCIÓN', 1)
    add_p(
        doc,
        'El presente manual técnico tiene como propósito documentar de manera estructurada los aspectos esenciales '
        'relacionados con el desarrollo, funcionamiento e implementación del Sistema Web FRECANVAL, desarrollado para '
        'Frecanval Cía. Ltda. Este documento está orientado a describir los componentes técnicos, arquitectónicos y '
        'funcionales que conforman la solución, proporcionando una base clara para su comprensión, mantenimiento y evolución.',
        align='justify',
    )
    add_p(
        doc,
        'A lo largo del documento se abordan elementos clave del sistema, tales como la definición de requerimientos, '
        'el análisis de efectividad, la identificación de riesgos y la planificación del desarrollo, así como la descripción '
        'de la arquitectura implementada, el uso de tecnologías modernas y la integración de servicios mediante APIs. '
        'Asimismo, se presentan los criterios técnicos que garantizan el correcto funcionamiento del sistema, incluyendo '
        'aspectos de seguridad, rendimiento y control de acceso.',
        align='justify',
    )
    add_p(
        doc,
        'De igual manera, se expone el enfoque metodológico utilizado durante el proceso de desarrollo, detallando las fases, '
        'actividades e iteraciones que permitieron la construcción del sistema de forma ordenada e incremental. En conjunto, '
        'este manual constituye una guía técnica integral que respalda la implementación del sistema, asegurando la trazabilidad '
        'de sus procesos y facilitando su adecuada gestión dentro del entorno empresarial y académico.',
        align='justify',
    )

    add_heading_custom(doc, 'Objetivo', 1)
    add_p(
        doc,
        'Establecer una guía técnica estructurada que describa la arquitectura, componentes, funcionamiento y lineamientos '
        'de implementación del sistema web FRECANVAL para la gestión de cotizaciones, catálogo y asistente de preventa, '
        'con el fin de facilitar su comprensión, mantenimiento, despliegue y evolución.',
        align='justify',
    )

    # -------- ETAPA INICIAL --------
    add_heading_custom(doc, 'Etapa Inicial', 1)
    add_heading_custom(doc, 'Requerimientos del sistema', 2)
    add_p(
        doc,
        'Los requerimientos del sistema establecen las condiciones y capacidades necesarias para el correcto funcionamiento '
        'del sistema web FRECANVAL, definiendo tanto los aspectos funcionales como los atributos de calidad que aseguran '
        'su eficiencia, seguridad e integración dentro del entorno de Frecanval Cía. Ltda.',
        align='justify',
    )

    add_heading_custom(doc, 'Requisitos Funcionales', 3)
    add_p(
        doc,
        'Los requisitos funcionales describen las funciones y servicios que el sistema debe proporcionar para satisfacer '
        'las necesidades del usuario, definiendo de manera clara las acciones, procesos y comportamientos que permiten la '
        'gestión eficiente de cotizaciones, catálogo y consultas de preventa.',
        align='justify',
    )

    add_heading_custom(doc, 'Requisitos Funcionales Generales', 4)
    add_bullets(doc, [
        'El sistema deberá permitir la gestión integral de cotizaciones, incluyendo registro, consulta, modificación, cambio de estado y generación de PDF.',
        'El sistema deberá autenticar a los usuarios mediante usuario y contraseña, garantizando el acceso seguro a las funcionalidades.',
        'El sistema deberá gestionar roles y permisos de usuario (Administrador, Jefe de ventas, Asesor), restringiendo el acceso según el perfil asignado.',
        'El sistema deberá mantener un catálogo maestro de ítems, proveedores, categorías, cuadrillas y opciones de lista.',
        'El sistema deberá calcular automáticamente precios unitarios, subtotales, IVA (15 %) y total de cada cotización.',
        'El sistema deberá generar documentos PDF de cotización con identidad corporativa y almacenarlos por año.',
        'El sistema deberá ofrecer un dashboard con indicadores por estado, vendedor y categoría, con filtro mes/año.',
        'El sistema deberá integrar un asistente virtual de preventa que consulte el catálogo mediante API de OpenAI (enfoque RAG).',
        'El sistema deberá permitir la exportación de cotizaciones a Excel y el acceso a un repositorio de PDFs.',
    ])

    add_table(
        doc,
        ['ID', 'Requisito', 'Descripción', 'Prioridad', 'Fuente'],
        [
            ['RF-G01', 'Gestión de cotizaciones', 'CRUD de cotizaciones, detalle de ítems y estados (Pendiente, Aprobada, Rechazada, Adjudicada).', 'Alta', 'Frecanval / Ventas'],
            ['RF-G02', 'Autenticación de usuarios', 'Login/logout con sesión Django y validadores de contraseña.', 'Alta', 'Seguridad'],
            ['RF-G03', 'Gestión de roles y permisos', 'Perfiles Administrador, Jefe ventas y Asesor; control en vistas/mixins.', 'Alta', 'Frecanval'],
            ['RF-G04', 'Catálogo', 'CRUD de proveedores, categorías, ítems, cuadrillas y listas desplegables.', 'Alta', 'Operaciones'],
            ['RF-G05', 'Cálculo comercial', 'Margen por ítem y composición de costos (lista, MO, movilización, materiales, otros).', 'Alta', 'Negocio'],
            ['RF-G06', 'PDF comercial', 'Generación/descarga de PDF; almacenamiento en media/<año>/.', 'Alta', 'Ventas'],
            ['RF-G07', 'Dashboard', 'Métricas por estado, vendedor y categoría; filtro temporal.', 'Media', 'Gerencia'],
            ['RF-G08', 'Asistente IA', 'Consultas en lenguaje natural sobre catálogo vía OpenAI.', 'Media', 'Preventa'],
            ['RF-G09', 'Exportación Excel', 'Exportar listado de cotizaciones filtradas.', 'Media', 'Ventas'],
            ['RF-G10', 'Repositorio PDF', 'Listado y acceso a PDFs generados.', 'Media', 'Ventas'],
        ],
        caption='Tabla 1: Requisitos Funcionales Generales',
    )

    # ---- RF específicos (módulos FRECANVAL + vacíos del esquema original) ----
    add_p(doc, 'Requisitos funcionales específicos', bold=True, size=12, space_before=8)

    add_p(doc, 'Módulo de Seguridad', bold=True, size=11, space_before=6)
    add_table(
        doc,
        ['ID', 'Requisito', 'Descripción'],
        [
            ['RF-SEG-01', 'Login / logout', 'Acceso mediante /login/; cierre de sesión en /logout/.'],
            ['RF-SEG-02', 'Gestión de usuarios', 'Modelo Usuario extendido (autenticacion.Usuario) con campo rol.'],
            ['RF-SEG-03', 'Asignación de permisos', 'Mixins: AdminRequiredMixin, JefeVentasRequiredMixin, AsesorRequiredMixin, CatalogoWriteRequiredMixin.'],
            ['RF-SEG-04', 'Control de acceso', 'Restricción de funcionalidades según rol; panel /admin/ para superusuarios.'],
        ],
        caption='Tabla 2: Requisitos Funcionales del Módulo de Seguridad',
    )

    add_p(doc, 'Módulo de Catálogos', bold=True, size=11, space_before=6)
    add_table(
        doc,
        ['ID', 'Requisito', 'Descripción'],
        [
            ['RF-CAT-01', 'Proveedores', 'Alta, edición, listado y eliminación; búsqueda y filtro múltiple por ciudad.'],
            ['RF-CAT-02', 'Categorías / líneas', 'Gestión de categorías de negocio asociadas a ítems.'],
            ['RF-CAT-03', 'Ítems', 'Productos con costo, proveedor, categoría, modelo, unidad y marca; filtro por categoría.'],
            ['RF-CAT-04', 'Cuadrillas', 'Registro de cuadrillas/trabajadores; búsqueda y filtro por ciudad.'],
            ['RF-CAT-05', 'Listas desplegables', 'OpcionLista por tipo: preventa, línea, marca, tipo proyecto, especialidad, factura.'],
        ],
        caption='Tabla 3: Requisitos Funcionales del Módulo de Catálogos',
    )

    add_p(doc, 'Módulo de Cotizaciones', bold=True, size=11, space_before=6)
    add_table(
        doc,
        ['ID', 'Requisito', 'Descripción'],
        [
            ['RF-COT-01', 'Crear / editar cotización', 'Formulario con cliente, proceso asociado, condiciones comerciales y listas.'],
            ['RF-COT-02', 'Detalle de ítems', 'Agregar/editar/eliminar líneas; precio desde catálogo y margen configurable.'],
            ['RF-COT-03', 'Numeración', 'Formato Q-<año>-<secuencia> con secuencia incremental anual.'],
            ['RF-COT-04', 'Estados', 'Pendiente, Aprobada, Rechazada, Adjudicada; adjudicación con fecha.'],
            ['RF-COT-05', 'PDF', 'Vista de exportación PDF con logo y firma; almacenamiento por año.'],
            ['RF-COT-06', 'Excel', 'Exportación masiva de cotizaciones filtradas.'],
        ],
        caption='Tabla 4: Requisitos Funcionales del Módulo de Cotizaciones',
    )

    add_p(doc, 'Módulo de Dashboard / Reportes', bold=True, size=11, space_before=6)
    add_table(
        doc,
        ['ID', 'Requisito', 'Descripción'],
        [
            ['RF-DAS-01', 'Filtro temporal', 'Selección de mes y año sobre fecha_creacion.'],
            ['RF-DAS-02', 'Por estado', 'Conteo de cotizaciones por estado en el periodo.'],
            ['RF-DAS-03', 'Por vendedor', 'Totales y montos por asesor/ventas.'],
            ['RF-DAS-04', 'Por categoría', 'Agregación de ítems cotizados por categoría.'],
        ],
        caption='Tabla 5: Requisitos Funcionales del Módulo de Dashboard / Reportes',
    )

    add_p(doc, 'Módulo de Asistente de Preventa (IA)', bold=True, size=11, space_before=6)
    add_table(
        doc,
        ['ID', 'Requisito', 'Descripción'],
        [
            ['RF-ASI-01', 'Consulta autenticada', 'Endpoint de consulta solo con sesión activa.'],
            ['RF-ASI-02', 'Recuperación (RAG)', 'Contexto construido desde el catálogo de ítems.'],
            ['RF-ASI-03', 'Generación', 'Modelo gpt-4o-mini vía langchain-openai; temperatura 0.'],
            ['RF-ASI-04', 'Restricción', 'Respuestas limitadas a la base de conocimiento del sistema.'],
        ],
        caption='Tabla 6: Requisitos Funcionales del Módulo de Asistente IA',
    )

    # Módulos del esquema original sin equivalente → en blanco
    for titulo in [
        'Módulo de Gestión de Reservas',
        'Módulo de Gestión de Escenarios Deportivos',
        'Módulo de Integración al CAS',
        'Módulo de Auditoría',
        'Módulo de Gestión del Cronograma',
        'Módulo de Gestión de Turnos',
        'Módulo de Notificaciones',
        'Módulo de Solicitudes de Reservas',
        'Módulo de Procesamiento y Análisis',
    ]:
        add_p(doc, titulo, bold=True, size=11, space_before=8)
        add_blank(doc)

    # -------- RNF --------
    add_heading_custom(doc, 'Requisitos no funcionales', 3)
    add_table(
        doc,
        ['ID', 'Categoría', 'Atributo', 'Descripción'],
        [
            ['RNF-01', 'Usabilidad', 'Interfaz web', 'UI responsiva con Bootstrap 5; navegación por menú lateral.'],
            ['RNF-02', 'Rendimiento', 'Tiempos de respuesta', 'Operaciones CRUD y PDF en tiempos aceptables en entorno local estándar.'],
            ['RNF-03', 'Disponibilidad', 'Servicio web', 'Despliegue con Gunicorn; soporte Railway y PostgreSQL.'],
            ['RNF-04', 'Seguridad', 'Transporte', 'HTTPS en producción; cookies seguras cuando DEBUG=False.'],
            ['RNF-05', 'Seguridad', 'CSRF', 'Protección CSRF; orígenes confiables configurables.'],
            ['RNF-06', 'Seguridad', 'Secretos', 'SECRET_KEY, DB_*, OPENAI_API_KEY y DATABASE_URL vía variables de entorno.'],
            ['RNF-07', 'Mantenibilidad', 'Arquitectura', 'Aplicación Django modular (autenticacion, catalogos, cotizaciones, asistente).'],
            ['RNF-08', 'Portabilidad', 'Entornos', 'Misma base de código para local (.env) y nube (DATABASE_URL).'],
            ['RNF-09', 'Interoperabilidad', 'API externa', 'Integración con OpenAI Chat Completions (LangChain).'],
            ['RNF-10', 'Escalabilidad', 'Estáticos', 'WhiteNoise para archivos estáticos en producción.'],
            ['RNF-11', 'Localización', 'Idioma y zona', 'LANGUAGE_CODE=es-ec; TIME_ZONE=America/Guayaquil.'],
            ['RNF-12', 'Persistencia', 'Medios', 'PDFs en MEDIA_ROOT; volumen persistente recomendado en nube.'],
            ['RNF-13', 'Arquitectura y tecnologías', 'Stack', 'Django 6.1 + PostgreSQL + Bootstrap 5 + Gunicorn + WhiteNoise + xhtml2pdf + LangChain OpenAI.'],
            ['RNF-14', 'Mantenibilidad', 'Facilidad de mantenimiento', '[Pendiente de completar]'],
            ['RNF-15', 'Portabilidad', 'Adaptabilidad', '[Pendiente de completar]'],
            ['RNF-16', 'Portabilidad', 'Instalación', 'Instalación local documentada en scripts/INSTALACION_LOCAL.md y script SQL todo-en-uno.'],
            ['RNF-17', 'Seguridad / Trazabilidad', 'Registro de actividades', '[Pendiente de completar]'],
        ],
        caption='Tabla 7: Requisitos no Funcionales',
    )

    # -------- FACTIBILIDAD --------
    add_heading_custom(doc, 'Estudio de factibilidad', 2)

    add_heading_custom(doc, 'Resumen Ejecutivo', 3)
    add_p(
        doc,
        'El presente estudio evalúa la viabilidad de desarrollar e implementar el sistema web FRECANVAL para digitalizar '
        'la gestión de cotizaciones y catálogo de Frecanval Cía. Ltda., utilizando Django, PostgreSQL y despliegue en la nube. '
        'El análisis abarca los ámbitos técnico, económico, legal, operacional y de tiempo.',
        align='justify',
    )

    add_heading_custom(doc, 'Antecedentes del Proyecto', 3)
    add_p(
        doc,
        'Frecanval Cía. Ltda. gestiona ofertas comerciales con múltiples variables (costo de lista, mano de obra, movilización, '
        'margen, IVA y condiciones de pago). Antes del sistema, la elaboración de cotizaciones dependía de plantillas dispersas '
        'y copia manual de datos maestros. El sistema centraliza el catálogo, automatiza cálculos y archiva PDFs por año.',
        align='justify',
    )

    add_heading_custom(doc, 'Contexto del Proyecto', 3)
    add_p(
        doc,
        'El sistema se desarrolla en el contexto académico-profesional de la carrera de Software y del entorno empresarial del '
        'cliente Frecanval, priorizando usabilidad para asesores comerciales y control de acceso por roles.',
        align='justify',
    )

    add_heading_custom(doc, 'Alcance del Estudio de Factibilidad', 3)
    add_p(
        doc,
        'El estudio tiene como objetivo evaluar la viabilidad del desarrollo e implementación del sistema propuesto, '
        'considerando aspectos técnicos, económicos, legales, operacionales y temporales.',
        align='justify',
    )

    add_heading_custom(doc, 'Factibilidad Económica', 3)
    add_blank(doc, '[Completar tabla de costos: hardware, software, hosting, API OpenAI, etc.]')
    add_table(
        doc,
        ['CANTIDAD', 'NOMBRE DEL PRODUCTO', 'VALOR UNITARIO (USD)', 'VALOR TOTAL (USD)'],
        [
            ['', 'HARDWARE', '', ''],
            ['', '', '', ''],
            ['', 'SOFTWARE / SERVICIOS', '', ''],
            ['', 'Hosting (Railway u homólogo)', '', ''],
            ['', 'OpenAI API (uso interno)', '', ''],
            ['', 'TOTAL', '', ''],
        ],
        caption='Tabla 8: Factibilidad Económica (pendiente de valores)',
    )

    add_heading_custom(doc, 'Factibilidad Técnica', 3)
    add_bullets(doc, [
        'Lenguaje: Python 3.12+.',
        'Framework: Django 6.1.',
        'Base de datos: PostgreSQL.',
        'Dependencias principales: psycopg2-binary, python-dotenv, gunicorn, whitenoise, langchain-openai, xhtml2pdf.',
        'Interfaz: plantillas Django + Bootstrap 5 + Bootstrap Icons.',
    ])

    add_heading_custom(doc, 'Factibilidad Operacional', 3)
    add_p(
        doc,
        'El sistema está orientado a asesores y administradores con capacitación mínima. Los flujos principales (login, '
        'crear cotización, agregar ítems, generar PDF, consultar dashboard) están disponibles en la interfaz web.',
        align='justify',
    )

    add_heading_custom(doc, 'Factibilidad Legal', 3)
    add_blank(doc)

    add_heading_custom(doc, 'Factibilidad de Recursos', 3)
    add_p(doc, 'Tipos y cantidad de recursos necesarios', bold=True)
    add_blank(doc)
    add_p(doc, 'Personal adicional', bold=True)
    add_blank(doc)
    add_p(doc, 'Afectación a las operaciones y dependencias', bold=True)
    add_blank(doc)
    add_p(doc, 'Procedimientos de desarrollo y consideraciones organizacionales', bold=True)
    add_blank(doc)

    add_heading_custom(doc, 'Factibilidad de Tiempo', 3)
    add_blank(doc)

    add_heading_custom(doc, 'Recomendaciones y Aprobación', 3)
    add_blank(doc)

    # -------- RIESGOS --------
    add_heading_custom(doc, 'Análisis de riesgos', 2)
    add_heading_custom(doc, 'Proceso de Gestión de Riesgos', 3)
    for paso in ['Identificación', 'Análisis', 'Evaluación', 'Tratamiento', 'Monitoreo']:
        add_p(doc, paso, bold=True)
        add_blank(doc)

    add_heading_custom(doc, 'Matriz de Probabilidad e Impacto', 3)
    add_blank(doc)
    add_p(doc, 'Matriz de Riesgo', bold=True)
    add_table(
        doc,
        ['Módulo', 'Riesgo', 'Prob.', 'Impacto', 'Mitigación'],
        [
            ['Seguridad', 'Filtración de .env o claves API', 'Media', 'Alto', '.gitignore, secretos solo en servidor'],
            ['Cotizaciones', 'Error en cálculo de margen/IVA', 'Baja', 'Alto', 'Método recalcular(); pruebas de negocio'],
            ['Catálogo', 'Datos desactualizados', 'Media', 'Medio', 'CRUD web; poblar_bd / fixtures'],
            ['Asistente IA', 'Alucinaciones', 'Media', 'Medio', 'Prompt restrictivo; temperatura 0'],
            ['Despliegue', 'Pérdida de PDFs en disco efímero', 'Media', 'Alto', 'Volumen persistente MEDIA_ROOT'],
            ['Base de datos', 'Fallo de conexión en producción', 'Baja', 'Alto', 'DATABASE_URL, SSL, respaldos'],
        ],
        caption='Tabla 9: Matriz de Riesgo (FRECANVAL)',
    )

    add_heading_custom(doc, 'Identificación de Riesgos por Módulo', 3)
    for titulo in [
        'Módulo de Seguridad',
        'Módulo de Catálogos',
        'Módulo de Cotizaciones',
        'Módulo de Dashboard / Reportes',
        'Módulo de Asistente IA',
        'Módulo de Gestión de Reservas',
        'Módulo de Gestión de escenarios deportivos',
        'Módulo de Integración al CAS',
        'Módulo de Auditoría',
        'Módulo de Gestión del cronograma',
        'Módulo de Gestión de Turnos',
        'Módulo de Notificaciones',
        'Módulo de Solicitudes de Reservas',
        'Módulo de Procesamiento y Análisis',
    ]:
        add_p(doc, titulo, bold=True, space_before=6)
        add_blank(doc)

    add_heading_custom(doc, 'Conclusiones', 3)
    add_p(
        doc,
        'Los riesgos identificados son mitigables con buenas prácticas de configuración, respaldos y validaciones de negocio. '
        'Los módulos no aplicables al alcance FRECANVAL se mantienen como apartados en blanco conforme a la estructura del formato de referencia.',
        align='justify',
    )

    # -------- METODOLOGÍA --------
    add_heading_custom(doc, 'Descripción General de la Metodología', 1)
    add_p(
        doc,
        'Se aplicó Scrum con backlog priorizado por el cliente académico/empresarial, sprints con entregables demostrables '
        'y retrospectivas orientadas a mejorar la UX (formularios, dashboard, búsquedas y listados).',
        align='justify',
    )

    add_heading_custom(doc, 'Fundamentación', 2)
    add_bullets(doc, [
        'Sistema modular. - Apps Django independientes (autenticacion, catalogos, cotizaciones, asistente) permiten incrementar funcionalidades de forma ordenada.',
        'Entregas frecuentes y continuas al cliente. - Módulos terminados se demuestran de forma incremental (catálogo, cotización, PDF, dashboard, IA).',
        'Previsible inestabilidad de requisitos: es posible incorporar más funcionalidades de las inicialmente identificadas.',
        'Es posible que durante la ejecución del proyecto se altere el orden de recepción de módulos o historias de usuario.',
        'Para el cliente resulta difícil precisar la dimensión completa del sistema y su crecimiento puede continuar en el tiempo.',
        'Integración con infraestructura existente. - PostgreSQL local/nube y API OpenAI mediante variables de entorno.',
    ])

    add_heading_custom(doc, 'Valores de trabajo', 2)
    add_bullets(doc, [
        'Autonomía del equipo',
        'Respeto en el equipo',
        'Responsabilidad y auto-disciplina',
        'Foco en la tarea',
        'Información, transparencia y visibilidad.',
    ])

    add_heading_custom(doc, 'Personas y roles del proyecto', 2)
    add_blank(doc, '[Completar roles del equipo de desarrollo / tutor / empresa]')
    add_table(
        doc,
        ['Rol', 'Responsabilidad'],
        [
            ['', ''],
            ['', ''],
            ['', ''],
        ],
        caption='Tabla: Roles del proyecto',
    )
    add_p(
        doc,
        'De manera complementaria, en la siguiente tabla se describen los tipos de usuarios del sistema y los roles '
        'funcionales que desempeñan al interactuar con la aplicación.',
        align='justify',
    )
    add_table(
        doc,
        ['Rol del sistema', 'Descripción'],
        [
            ['ADMINISTRADOR', 'Acceso completo; gestión de usuarios y supervisión.'],
            ['JEFE_VENTAS', 'Ventas (líder); operación comercial y catálogo.'],
            ['ASESOR', 'Ventas; creación/edición de cotizaciones y consulta de catálogo.'],
        ],
        caption='Tabla: Roles del sistema',
    )

    add_heading_custom(doc, 'Artefactos', 2)
    add_bullets(doc, [
        'Pila de producto o Product Backlog',
        'Pila de sprint o Sprint Backlog',
        'Gráfica de producto o Burn Up',
        'Gráfica de avance o Burn Down.',
        'Reunión de inicio de sprint',
        'Reunión técnica diaria',
        'Reunión de cierre de sprint y entrega del incremento',
    ])

    add_heading_custom(doc, 'Pila del producto', 2)
    add_blank(doc)
    add_table(
        doc,
        ['Prioridad', 'Descripción'],
        [['Alta', ''], ['Media', ''], ['Baja', '']],
        caption='Tabla: Prioridades',
    )

    add_heading_custom(doc, 'Product backlog', 2)
    add_table(
        doc,
        ['ID', 'Historia / Ítem', 'Prioridad', 'Estado'],
        [
            ['PB-01', 'Autenticación y roles', 'Alta', 'Implementado'],
            ['PB-02', 'CRUD catálogo (ítems, proveedores, categorías, cuadrillas, listas)', 'Alta', 'Implementado'],
            ['PB-03', 'Cotizaciones con cálculo, estados y numeración', 'Alta', 'Implementado'],
            ['PB-04', 'PDF comercial y repositorio por año', 'Alta', 'Implementado'],
            ['PB-05', 'Dashboard gerencial', 'Media', 'Implementado'],
            ['PB-06', 'Asistente IA de preventa', 'Media', 'Implementado'],
            ['PB-07', 'Búsqueda automática, lupa e iconos en listados', 'Media', 'Implementado'],
            ['PB-08', 'Filtro múltiple por ciudad', 'Media', 'Implementado'],
            ['PB-09', 'Jerarquía de categorías / subgrupos', 'Alta', 'Pendiente'],
            ['PB-10', 'Rediseño de base de datos (jerarquía)', 'Alta', 'Pendiente'],
            ['PB-11', '', '', ''],
            ['PB-12', '', '', ''],
        ],
        caption='Tabla: Product Backlog (FRECANVAL)',
    )

    add_heading_custom(doc, 'Pila del Sprint', 2)
    add_blank(doc)

    add_heading_custom(doc, 'Sprint', 2)
    add_table(
        doc,
        ['Sprint', 'Objetivo', 'Entregables'],
        [
            ['1', 'Configuración base', 'Repo Git, Django, PostgreSQL, login, roles, .env.example'],
            ['2', 'Catálogos', 'Modelos y CRUD proveedores, ítems, categorías, listas, cuadrillas'],
            ['3', 'Cotizaciones core', 'Cliente, cabecera, detalle, cálculos, numeración'],
            ['4', 'PDF y medios', 'Plantilla PDF, logo/firma, carpeta por año'],
            ['5', 'Dashboard y permisos', 'Métricas, filtros, mixins ventas/admin'],
            ['6', 'Asistente y despliegue', 'RAG OpenAI, Railway, Gunicorn, WhiteNoise, fixture/SQL'],
            ['7', 'UX listados', 'Paginación 6, búsqueda automática, ciudades, branding empresa'],
            ['8', '[Pendiente]', '[Pendiente de completar]'],
        ],
        caption='Tabla: Plan de sprints (referencia FRECANVAL v1.0)',
    )
    add_blank(doc, '[Detallar historias de usuario, criterios de aceptación y burndown por sprint según normativa]')

    # -------- CIERRE --------
    add_heading_custom(doc, 'CONCLUSIONES', 1)
    add_p(
        doc,
        'El Sistema Web FRECANVAL v1.0 cumple el objetivo de digitalizar el ciclo de preventa y cotización de Frecanval '
        'Cía. Ltda., integrando catálogo, cálculo comercial, documentos PDF, indicadores gerenciales y asistencia por IA '
        'acotada al inventario registrado. La arquitectura Django monolítica resulta apropiada para el tamaño del proyecto '
        'y facilita el mantenimiento académico y empresarial.',
        align='justify',
    )
    add_blank(doc, '[Ampliar conclusiones según resultados finales de la tesis]')

    add_heading_custom(doc, 'RECOMENDACIONES', 1)
    add_blank(doc)

    add_heading_custom(doc, 'GLOSARIO (OPCIONAL)', 1)
    add_table(
        doc,
        ['Término', 'Definición'],
        [
            ['Cotización', 'Documento comercial con ítems, costos, margen, IVA y total.'],
            ['Catálogo', 'Conjunto de ítems, proveedores, categorías, cuadrillas y listas.'],
            ['RAG', 'Retrieval-Augmented Generation: respuesta de IA basada en datos del sistema.'],
            ['', ''],
            ['', ''],
        ],
        caption='Tabla: Glosario',
    )

    add_heading_custom(doc, 'ANEXOS', 1)
    add_blank(doc, 'Anexo A: Capturas de pantalla — [Pendiente]')
    add_blank(doc, 'Anexo B: Manual de usuario resumido — [Pendiente]')
    add_blank(doc, 'Anexo C: Diccionario de datos — [Pendiente]')
    add_blank(doc, 'Anexo D: Historias de usuario completas por sprint — [Pendiente]')

    doc.save(OUT)
    print(f'Generado: {OUT}')


if __name__ == '__main__':
    build()
