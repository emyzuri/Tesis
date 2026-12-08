# MANUAL TÉCNICO DEL SISTEMA WEB PARA LA GESTIÓN DE COTIZACIONES, CATÁLOGO Y ASISTENTE DE PREVENTA DE FRECANVAL CÍA. LTDA.

**AUTORES:**  
[NOMBRE COMPLETO AUTOR 1]  
[NOMBRE COMPLETO AUTOR 2]  

[Riobamba / Guayaquil — Ecuador]  
Año 2026  

© 2026, [Autor 1] y [Autor 2]. Se autoriza la reproducción total o parcial, con fines académicos, por cualquier medio o procedimiento, incluyendo la cita bibliográfica del documento, siempre y cuando se reconozca el derecho de autor.

---

## ÍNDICE DE CONTENIDO

*(Registrar en Word los títulos de este documento con la numeración y estilo exigidos por la normativa de la ESPOCH.)*

---

## ÍNDICE DE TABLAS

*(Generar automáticamente en Word a partir de las tablas numeradas de este documento.)*

---

## ÍNDICE DE ILUSTRACIONES

*(Registrar diagramas, capturas y figuras que se incorporen al acoplar el formato.)*

---

## Descripción de la Metodología de Trabajo

El desarrollo del sistema FRECANVAL se orientó bajo un enfoque **iterativo e incremental**, alineado con prácticas **ágiles (Scrum)**: backlog de producto, sprints de duración fija, entregables parciales y retrospectivas. Cada incremento priorizó valor de negocio (cotización digital, catálogo unificado, PDF comercial, tablero gerencial). La documentación técnica de este manual acompaña ese proceso y describe el estado actual del software en producción/demostración (versión 1.0).

---

## INTRODUCCIÓN

El presente manual técnico documenta de manera estructurada el **Sistema Web FRECANVAL**, desarrollado para **Frecanval Cía. Ltda.**, empresa dedicada a soluciones de climatización, refrigeración y proyectos afines. La solución reemplaza y centraliza procesos antes repartidos en hojas de cálculo y documentos sueltos, permitiendo a los asesores comerciales **elaborar cotizaciones** con ítems del catálogo, **calcular márgenes e IVA**, **generar PDF** con identidad corporativa, **consultar un repositorio de ofertas** y **visualizar indicadores** en un panel administrativo.

A lo largo del documento se describen requerimientos funcionales y no funcionales, arquitectura, stack tecnológico, modelo de datos, módulos implementados, criterios de seguridad y control de acceso por roles, integración con **API de OpenAI** para asistencia de preventa (RAG sobre el catálogo), estrategia de despliegue (**PostgreSQL**, entorno local y **Railway** con Gunicorn y WhiteNoise), gestión de riesgos, plan de pruebas y lineamientos de instalación y mantenimiento.

Este manual constituye la guía técnica de referencia para comprender, operar, desplegar y evolucionar el sistema dentro del contexto académico-profesional del proyecto de titulación y del entorno empresarial del cliente.

### Objetivo

Establecer una guía técnica estructurada que describa la **arquitectura**, **componentes**, **funcionamiento** e **implementación** del sistema web FRECANVAL, con el fin de facilitar su comprensión, mantenimiento, despliegue y evolución.

---

## Etapa Inicial

### Requerimientos del sistema

Los requerimientos definen las capacidades que el sistema debe ofrecer para soportar la **gestión comercial de cotizaciones**, el **mantenimiento del catálogo** (proveedores, ítems, categorías, cuadrillas, listas desplegables) y la **consulta asistida por IA**, garantizando trazabilidad de estados, seguridad de acceso y calidad de la información.

#### Requisitos funcionales generales

El sistema deberá permitir la gestión integral de **cotizaciones** (creación, edición, consulta, cambio de estado y generación de PDF).

El sistema deberá **autenticar** a los usuarios y restringir funcionalidades según **rol** (Administrador, Jefe de ventas, Asesor de ventas).

El sistema deberá mantener un **catálogo maestro** de productos/servicios vinculado a proveedores y categorías.

El sistema deberá calcular automáticamente **precios unitarios, subtotales, IVA (15 %) y total** de cada cotización a partir de costos y margen comercial.

El sistema deberá generar **documentos PDF** de cotización con logo y firma corporativa, almacenados por año en el repositorio de medios.

El sistema deberá ofrecer un **dashboard** con filtros por mes/año, estados, vendedores y categorías.

El sistema deberá integrar un **asistente virtual** que responda consultas sobre productos y precios usando únicamente datos del catálogo (enfoque RAG).

El sistema deberá permitir **exportación** de listados de cotizaciones a Excel.

El sistema deberá soportar **clientes** reutilizables y snapshot de datos del cliente en cada cotización.

**Tabla 1: Requisitos funcionales generales**

| ID | Requisito | Descripción | Prioridad | Fuente |
|----|-----------|-------------|-----------|--------|
| RF-G01 | Gestión de cotizaciones | CRUD de cotizaciones, ítems de detalle y estados (Pendiente, Aprobada, Rechazada, Adjudicada). | Alta | Frecanval / Ventas |
| RF-G02 | Autenticación | Login con usuario y contraseña; sesión Django. | Alta | Seguridad |
| RF-G03 | Roles y permisos | Perfiles Administrador, Jefe ventas y Asesor; reglas en vistas y mixins. | Alta | Frecanval |
| RF-G04 | Catálogo | CRUD de proveedores, categorías, ítems, cuadrillas y opciones de lista. | Alta | Operaciones |
| RF-G05 | Cálculo comercial | Margen por ítem, composición de costos (lista, MO, movilización, materiales, otros). | Alta | Negocio |
| RF-G06 | PDF comercial | Generación y descarga de PDF; almacenamiento en `media/<año>/`. | Alta | Ventas |
| RF-G07 | Dashboard | Métricas por estado, vendedor y categoría; filtro temporal. | Media | Gerencia |
| RF-G08 | Asistente IA | Consultas en lenguaje natural sobre catálogo vía API OpenAI. | Media | Preventa |
| RF-G09 | Exportación Excel | Exportar cotizaciones filtradas. | Media | Ventas |
| RF-G10 | Repositorio PDF | Listado y acceso a PDFs generados. | Media | Ventas |

*Elaborado por: [Autores], 2026.*

#### Requisitos funcionales específicos

##### Módulo de seguridad y autenticación

**Tabla 2: Requisitos funcionales del módulo de seguridad**

| ID | Requisito | Descripción |
|----|-----------|-------------|
| RF-SEG-01 | Login / logout | Acceso mediante `/login/`; cierre de sesión en `/logout/`. |
| RF-SEG-02 | Modelo de usuario | Usuario extendido (`autenticacion.Usuario`) con campo `rol`. |
| RF-SEG-03 | Control por rol | Mixins: `AdminRequiredMixin`, `JefeVentasRequiredMixin`, `AsesorRequiredMixin`, `CatalogoWriteRequiredMixin`. |
| RF-SEG-04 | Panel admin Django | Gestión avanzada vía `/admin/` para superusuarios. |
| RF-SEG-05 | Validación de contraseña | Validadores estándar de Django (`AUTH_PASSWORD_VALIDATORS`). |

##### Módulo de catálogos

**Tabla 3: Requisitos funcionales del módulo de catálogos**

| ID | Requisito | Descripción |
|----|-----------|-------------|
| RF-CAT-01 | Proveedores | Alta, edición, listado y eliminación (`/catalogos/proveedores/`). |
| RF-CAT-02 | Categorías | Gestión de líneas/categorías de negocio. |
| RF-CAT-03 | Ítems | Productos con costo, proveedor, categoría, modelo, unidad y marca. |
| RF-CAT-04 | Cuadrillas | Registro de cuadrillas/trabajadores (especialidad, factura, contacto). |
| RF-CAT-05 | Listas desplegables | `OpcionLista` por tipo: preventa, línea, marca, tipo proyecto, especialidad, factura. |
| RF-CAT-06 | Poblado inicial | Comando `poblar_bd` desde Excel corporativo; fixture `frecanval_datos.json`. |

##### Módulo de cotizaciones

**Tabla 4: Requisitos funcionales del módulo de cotizaciones**

| ID | Requisito | Descripción |
|----|-----------|-------------|
| RF-COT-01 | Crear cotización | Formulario con cliente, proceso asociado, condiciones comerciales y listas. |
| RF-COT-02 | Detalle de ítems | Agregar/editar/eliminar líneas; precio desde catálogo y margen configurable. |
| RF-COT-03 | Numeración | Formato `Q-<año>-<secuencia>` (secuencia inicial configurable). |
| RF-COT-04 | Estados | Transiciones a Pendiente, Aprobada, Rechazada, Adjudicada; adjudicación con fecha. |
| RF-COT-05 | Edición | Al modificar cotización o ítems, estado vuelve a Pendiente cuando aplica. |
| RF-COT-06 | API cliente | Endpoint JSON para autocompletar datos de cliente registrado. |
| RF-COT-07 | PDF | Vista `/cotizaciones/<id>/pdf/` con plantilla HTML → PDF (xhtml2pdf). |
| RF-COT-08 | Excel | Exportación masiva de cotizaciones. |

##### Módulo de dashboard y reportes

**Tabla 5: Requisitos funcionales del módulo de dashboard**

| ID | Requisito | Descripción |
|----|-----------|-------------|
| RF-DAS-01 | Filtro temporal | Selección de mes y año sobre `fecha_creacion`. |
| RF-DAS-02 | Por estado | Conteo de cotizaciones por estado en el periodo. |
| RF-DAS-03 | Por vendedor | Totales, pendientes, aprobadas, adjudicadas, rechazadas y monto por asesor. |
| RF-DAS-04 | Por categoría | Agregación de ítems cotizados por categoría de producto. |
| RF-DAS-05 | Acceso | Visible para usuarios autenticados; métricas sensibles orientadas a perfiles comerciales y admin. |

##### Módulo de asistente de preventa (IA)

**Tabla 6: Requisitos funcionales del módulo asistente**

| ID | Requisito | Descripción |
|----|-----------|-------------|
| RF-ASI-01 | Consulta autenticada | Endpoint POST `/asistente/` (vista `preguntar_ia`) solo con sesión activa. |
| RF-ASI-02 | Recuperación (RAG) | Construcción de contexto desde tabla `Item` y relaciones. |
| RF-ASI-03 | Generación | Modelo `gpt-4o-mini` vía `langchain-openai`; temperatura 0. |
| RF-ASI-04 | Restricción de alucinaciones | Prompt obliga a responder solo con base de conocimiento del sistema. |

#### Requisitos no funcionales

**Tabla 7: Requisitos no funcionales**

| ID | Categoría | Atributo | Descripción |
|----|-----------|----------|-------------|
| RNF-01 | Usabilidad | Interfaz web | UI responsiva con Bootstrap 5; navegación por menú lateral. |
| RNF-02 | Rendimiento | Tiempos de respuesta | Operaciones CRUD y PDF en segundos en entorno local estándar. |
| RNF-03 | Disponibilidad | Servicio web | Despliegue en Railway con Gunicorn; reconexión BD con `CONN_MAX_AGE`. |
| RNF-04 | Seguridad | Transporte | HTTPS en producción (`SECURE_SSL_REDIRECT`, cookies seguras). |
| RNF-05 | Seguridad | CSRF | Protección CSRF en formularios; orígenes confiables configurables. |
| RNF-06 | Seguridad | Secretos | `SECRET_KEY`, `DB_*`, `OPENAI_API_KEY` y `DATABASE_URL` vía variables de entorno. |
| RNF-07 | Mantenibilidad | Arquitectura | Aplicación Django modular por apps (`autenticacion`, `catalogos`, `cotizaciones`, `asistente`). |
| RNF-08 | Portabilidad | Entornos | Misma base de código para local (PostgreSQL + `.env`) y nube (`DATABASE_URL`). |
| RNF-09 | Interoperabilidad | API externa | Integración REST con OpenAI Chat Completions (LangChain). |
| RNF-10 | Escalabilidad | Estático | WhiteNoise para archivos estáticos en producción. |
| RNF-11 | Localización | Idioma y zona | `LANGUAGE_CODE = es-ec`, `TIME_ZONE = America/Guayaquil`. |
| RNF-12 | Persistencia | Medios | PDFs en `MEDIA_ROOT`; volumen persistente recomendado en Railway. |

*Elaborado por: [Autores], 2026.*

#### Arquitectura y tecnologías

El sistema implementa una **arquitectura web monolítica en capas** sobre **Django 6.1**, adecuada al alcance del proyecto y a la velocidad de entrega requerida:

| Capa | Tecnología | Responsabilidad |
|------|------------|-----------------|
| Presentación | HTML5, Bootstrap 5, plantillas Django | Vistas, formularios, dashboard, PDF HTML |
| Lógica de negocio | Vistas CBV/FBV, formularios, modelos | Cotizaciones, permisos, cálculos, exportaciones |
| Persistencia | PostgreSQL, ORM Django | Datos transaccionales y relaciones |
| Integración | LangChain OpenAI, xhtml2pdf | Asistente IA y generación PDF |
| Despliegue | Gunicorn, WhiteNoise, Railway | HTTP, estáticos, variables de entorno |

**Figura 1 (sugerida):** Diagrama de capas Cliente → Django (URLs → Vistas → Modelos) → PostgreSQL; rama lateral Asistente → OpenAI API.

**Estructura principal del repositorio:**

- `core/` — configuración (`settings.py`, `urls.py`, WSGI/ASGI).
- `autenticacion/` — usuario y roles.
- `catalogos/` — proveedores, ítems, categorías, cuadrillas, listas.
- `cotizaciones/` — clientes, cotizaciones, detalle, PDF, Excel.
- `asistente/` — endpoint IA.
- `templates/` — interfaz de usuario.
- `static/` — imágenes corporativas (logo, firma).
- `fixtures/` — datos iniciales JSON.
- `scripts/sql/` — script único PostgreSQL para réplica de BD local.

#### Estudio de factibilidad

##### Resumen ejecutivo

El proyecto FRECANVAL es **técnicamente viable**: utiliza software libre (Python, Django, PostgreSQL), equipo de desarrollo con competencias alineadas a la carrera de Software y una necesidad empresarial clara (digitalizar cotizaciones y catálogo). El impacto operativo es positivo: menos errores manuales en Excel, numeración uniforme, PDF profesional y visibilidad gerencial en el dashboard. La integración con OpenAI introduce costo variable por uso de API, mitigable con claves de entorno y políticas de uso interno.

##### Antecedentes del proyecto

Frecanval gestiona ofertas comerciales con múltiples variables (costo de lista, mano de obra, movilización, margen, IVA, condiciones de pago). Antes del sistema, la elaboración de una cotización dependía de plantillas dispersas y copia manual de datos maestros. El nuevo sistema **centraliza el catálogo**, **automatiza cálculos** y **archiva PDFs** por año, alineándose con el proceso comercial real de la empresa.

##### Alcance del estudio

Se evaluaron viabilidad **técnica** (stack probado), **económica** (herramientas libres + hosting moderado), **operacional** (capacitación mínima a asesores), **legal** (protección de datos de clientes y claves API) y **temporal** (entregas por sprints).

##### Factibilidad técnica

- Lenguaje: **Python 3.12+**.
- Framework: **Django 6.1**.
- BD: **PostgreSQL**.
- Dependencias: ver `requirements.txt` (psycopg2-binary, python-dotenv, gunicorn, whitenoise, langchain-openai, xhtml2pdf).

##### Factibilidad económica (referencial)

| Concepto | Observación |
|----------|-------------|
| Licencias | Django, PostgreSQL, Bootstrap: uso libre. |
| Hosting | Railway u homólogo (plan según tráfico). |
| OpenAI API | Costo por tokens; uso interno de asesores. |
| Hardware desarrollo | PC estándar + PostgreSQL local. |

*(Completar valores en dólares según presupuesto real de tesis.)*

#### Proceso de gestión de riesgos

##### Matriz de riesgo (extracto)

| Módulo | Riesgo | Prob. | Impacto | Mitigación |
|--------|--------|-------|---------|------------|
| Seguridad | Filtración de `.env` o claves API | Media | Alto | `.gitignore`, `.env.example`, secretos solo en servidor |
| Cotizaciones | Error en cálculo de margen/IVA | Baja | Alto | Propiedades `recalcular()` en detalle; pruebas unitarias de negocio |
| Catálogo | Datos desactualizados vs Excel | Media | Medio | Comando `poblar_bd`; procedimiento de actualización periódica |
| Asistente IA | Respuestas incorrectas (alucinación) | Media | Medio | Prompt restrictivo; temperatura 0; solo catálogo local |
| Despliegue | Pérdida de PDFs en disco efímero | Media | Alto | Volumen persistente en `MEDIA_ROOT` (Railway) |
| BD | Fallo de conexión en producción | Baja | Alto | `DATABASE_URL`, SSL, respaldos PostgreSQL |

---

## Descripción general de la metodología

Se aplicó **Scrum** con backlog priorizado por el cliente académico/empresarial:

1. **Product Backlog** — historias de usuario por módulo (catálogo, cotización, PDF, dashboard, permisos, IA).
2. **Sprint Planning** — selección de historias por sprint (2–3 semanas sugeridas).
3. **Daily / seguimiento** — revisión de avance en equipo de desarrollo.
4. **Sprint Review** — demostración a Frecanval (flujo cotización → PDF).
5. **Retrospectiva** — ajustes de UX (orden formulario, colores dashboard, listas desplegables).

**Tabla 8: Plan de sprints (referencia FRECANVAL v1.0)**

| Sprint | Objetivo principal | Entregables |
|--------|-------------------|-------------|
| 1 | Configuración base | Repo Git, Django, PostgreSQL, login, roles, `.env.example` |
| 2 | Catálogos | Modelos y CRUD proveedores, ítems, categorías, listas, cuadrillas |
| 3 | Cotizaciones core | Cliente, cabecera, detalle, cálculos, numeración |
| 4 | PDF y medios | Plantilla PDF, logo/firma, carpeta por año |
| 5 | Dashboard y permisos | Métricas, filtros, mixins ventas/admin |
| 6 | Asistente y despliegue | RAG OpenAI, Railway, Gunicorn, WhiteNoise, fixture SQL |

*(Detallar historias de usuario por sprint en anexo si la normativa lo exige.)*

---

## Diseño e implementación

### Modelo de datos

**Entidades principales de negocio:**

| Tabla (ORM) | Descripción | Relaciones clave |
|-------------|-------------|------------------|
| `Usuario` | Usuario del sistema y rol comercial | — |
| `Proveedor` | Proveedor de ítems | 1:N → `Item` |
| `Categoria` | Línea / categoría | 1:N → `Item` |
| `Item` | Producto/servicio cotizable | N:1 proveedor, categoría |
| `OpcionLista` | Valores de listas desplegables | Por `tipo` |
| `Cuadrilla` | Cuadrillas de trabajo | — |
| `Cliente` | Cliente recurrente | 1:N → `Cotizacion` |
| `Cotizacion` | Cabecera de oferta | N:1 asesor, cliente; estados |
| `DetalleCotizacion` | Línea de cotización | N:1 cotización, ítem |

**Figura 2 (sugerida):** Diagrama entidad-relación con las nueve entidades anteriores.

Además existen tablas de soporte de Django (`django_session`, `django_migrations`, `auth_*`, etc.).

### Reglas de negocio relevantes

- **IVA:** 15 % sobre subtotal de detalles.
- **Margen por defecto:** 62 % (`MARGEN_DEFAULT`) sobre costo unitario compuesto.
- **Costo unitario:** suma de precio lista, mano de obra, movilización, materiales de instalación y otros.
- **Precio unitario de venta:** costo unitario × (1 + margen).
- **Numeración:** prefijo `Q-<año>-` con secuencia incremental anual.

### Mapa de URLs principales

| Ruta | Función |
|------|---------|
| `/` | Inicio |
| `/login/`, `/logout/` | Autenticación |
| `/dashboard/` | Panel de indicadores |
| `/catalogos/*` | CRUD catálogo |
| `/cotizaciones/` | Listado y flujo de cotizaciones |
| `/cotizaciones/<id>/pdf/` | PDF |
| `/cotizaciones/repositorio/` | Repositorio PDF |
| `/asistente/` | API asistente IA |
| `/admin/` | Administración Django |

### Instalación y configuración

**Local:**

1. Clonar repositorio desde GitHub.
2. Crear base PostgreSQL `frecanval_db` (script `scripts/sql/frecanval_postgres_todo_en_uno.sql` o `migrate` + `loaddata`).
3. Copiar `.env.example` → `.env` (`DB_NAME`, `DB_USER`, `DB_PASSWORD`, `OPENAI_API_KEY` opcional).
4. `python -m venv venv` → `pip install -r requirements.txt` → `python manage.py migrate` (si no se usó SQL completo).
5. `python manage.py crear_usuarios_frecanval` → `python manage.py loaddata fixtures/frecanval_datos.json` (opcional).
6. `python manage.py runserver` → http://127.0.0.1:8000/login/

**Usuarios demo:** `admin` / `Admin123*`; `ventas1` / `ventas1` (y ventas2, ventas3).

**Producción (Railway):** ver `scripts/railway_post_deploy.md`, `Procfile`, variables `DATABASE_URL`, `SECRET_KEY`, `DEBUG=False`, dominio en `ALLOWED_HOSTS`.

---

## Pruebas

### Tipos de prueba aplicados o planificados

| Tipo | Alcance | Herramienta |
|------|---------|-------------|
| Unitarias | Modelos, numeración, `recalcular()` | `django.test`, apps `catalogos`, `cotizaciones`, `autenticacion` |
| Integración | Flujo login → crear cotización → agregar ítem → PDF | Navegador / pruebas manuales |
| Seguridad | Acceso denegado sin login; roles en catálogo | Sesiones Django, mixins |
| Aceptación | Validación con asesor Frecanval | Lista de verificación UAT |

**Tabla 9: Ejemplo de casos de prueba de aceptación**

| # | Caso | Resultado esperado |
|---|------|-------------------|
| 1 | Login asesor | Acceso a cotizaciones y catálogo |
| 2 | Crear cotización con 2 ítems | Totales e IVA coherentes |
| 3 | Generar PDF | Archivo descargable con logo |
| 4 | Cambiar estado a Adjudicada | Registro de fecha y campos de adjudicación |
| 5 | Dashboard filtro mes | Datos acotados al periodo |
| 6 | Pregunta al asistente sobre ítem existente | Respuesta con precio del catálogo |

---

## Despliegue

1. **Build:** instalación de dependencias desde `requirements.txt`.
2. **Migraciones:** `python manage.py migrate` (producción).
3. **Estáticos:** `python manage.py collectstatic` (WhiteNoise).
4. **Servidor:** Gunicorn (`Procfile`: bind puerto Railway).
5. **Base de datos:** PostgreSQL gestionado; cadena `DATABASE_URL`.
6. **Medios:** volumen o almacenamiento externo para `MEDIA_ROOT` (PDFs).

**Figura 3 (sugerida):** Diagrama de despliegue Railway (usuario → HTTPS → Gunicorn → Django → PostgreSQL / volumen media).

---

## Mantenimiento y evolución

- Actualizar catálogo vía interfaz web o comando `poblar_bd` (evaluar impacto en cotizaciones históricas).
- Regenerar volcado SQL con `scripts/generar_sql_postgres.py` para nuevos desarrolladores.
- Rotar `SECRET_KEY` y claves API ante incidentes.
- Respaldos periódicos de PostgreSQL y carpeta `media/`.
- Evolución sugerida v2: auditoría de cambios, notificaciones por correo, firma digital, multi-sucursal.

---

## CONCLUSIONES

El **Sistema Web FRECANVAL v1.0** cumple el objetivo de digitalizar el ciclo de **preventa y cotización** de Frecanval Cía. Ltda., integrando catálogo, cálculo comercial, documentos PDF, indicadores gerenciales y asistencia por IA acotada al inventario registrado. La arquitectura Django monolítica resulta apropiada para el tamaño del proyecto, facilita el mantenimiento académico y empresarial, y permite despliegue en la nube con costos contenidos.

La documentación de requerimientos, riesgos, pruebas y despliegue contenida en este manual proporciona **trazabilidad técnica** para la tesis y una base sólida para operación y mejoras futuras. Se recomienda mantener sincronizados el manual, el repositorio Git y los scripts de base de datos ante cada versión mayor.

---

## REFERENCIAS BIBLIOGRÁFICAS

*(Ajustar formato APA 7 según normativa ESPOCH.)*

Django Software Foundation. (2025). *Django documentation* (versión 6.1). https://docs.djangoproject.com/

PostgreSQL Global Development Group. (2025). *PostgreSQL documentation*. https://www.postgresql.org/docs/

OpenAI. (2025). *API reference*. https://platform.openai.com/docs/

Bootstrap Team. (2025). *Bootstrap documentation* (v5). https://getbootstrap.com/docs/

Sommerville, I. (2011). *Ingeniería del software* (9.ª ed.). Pearson.

Pressman, R. S., & Maxim, B. R. (2020). *Ingeniería del software: Un enfoque práctico* (9.ª ed.). McGraw-Hill.

---

## ANEXOS (sugeridos al pasar a Word)

- **Anexo A:** Capturas de pantalla (login, cotización, PDF, dashboard, asistente).
- **Anexo B:** Manual de usuario resumido (pasos cotización).
- **Anexo C:** Diccionario de datos (campos por modelo).
- **Anexo D:** Historias de usuario completas por sprint.

---

*Fin del documento — Manual Técnico FRECANVAL v1.0 — Borrador para acoplar al formato institucional.*
