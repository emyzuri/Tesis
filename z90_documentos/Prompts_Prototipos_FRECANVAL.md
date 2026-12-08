# Prompts para prototipos FRECANVAL (Google Stitch / Figma Make)

## Cómo usarlos

1. Entra a Google Stitch (https://stitch.withgoogle.com) y crea un proyecto de tipo **Web**.
2. Pega primero el **Prompt 0 (sistema de diseño)**. Así todas las pantallas salen con el mismo estilo.
3. Luego pega los prompts de las pantallas **uno por uno**, en el mismo proyecto.
4. Para corregir, pide **un cambio concreto a la vez** (por ejemplo: "Make the search bar wider"), no "mejóralo".
5. Cuando estén listas, usa **Export → Figma**, pega en Figma y conecta las pantallas para el prototipo con clics (o usa el Prompt Figma Make del final).

Los prompts están en inglés porque la IA responde mejor así, pero todos piden que **los textos de la pantalla salgan en español**.

---

## Prompt 0: sistema de diseño (pegar primero)

```
Design system for a desktop web app called "FRECANVAL", a quotation and product catalog system for the company "FRECANVAL Cía. Ltda." (HVAC and refrigeration solutions, Ecuador).

All UI text must be in Spanish.

Style: clean, modern, professional B2B admin dashboard. Light gray background (#F4F5F7), white cards with 10px rounded corners, soft shadows, thin borders (#E5E7EB).
Primary color: dark red #99151B (buttons, active menu item, icons, highlights).
Secondary color: gold #B89346 (secondary buttons, accents, outlines).
Text: dark gray #1F2937, muted text #6B7280.
Font: Inter. Compact sizes (body 14px, table text 13px, uppercase small table headers).
Icons: Bootstrap Icons style, outline.

Layout: fixed left sidebar (220px, white) with the company logo and the text "FRECANVAL / Cía. Ltda." at the top, grouped menu sections, and the logged-in user name, role and a "Cerrar sesión" button at the bottom. Main content area on the right with page title, subtitle and action buttons aligned right.

Menu sections:
- "Principal": Inicio, Dashboard, Cotizaciones, PDFs
- "Catálogo": Ítems, Categorías, Proveedores, Cuadrillas, Listas

Reusable components: search input with a magnifying glass icon inside, filter card above tables, compact tables with hover rows, icon-only edit (pencil) and delete (trash) buttons, status badges, pagination showing "Pág. 1 de 3 · 18 registros" with Anterior / Siguiente, floating round red chat button at the bottom right for an AI assistant.
```

---

## Prompt 1: Inicio de sesión

```
Create the login screen for FRECANVAL using the design system.
Centered white card on a light gray background. Company logo at the top, title "FRECANVAL Cía. Ltda.", subtitle "Sistema de cotizaciones y catálogo".
Fields: "Usuario" and "Contraseña" (with show/hide eye icon). Primary red button "Ingresar".
No sidebar on this screen. Small footer text "© 2026 FRECANVAL Cía. Ltda.".
```

## Prompt 2: Inicio

```
Create the home screen ("Inicio") with the sidebar, "Inicio" active.
Welcome header: "Bienvenido, [nombre del usuario]" and the user role badge (Administrador / Ventas).
Below, a grid of large clickable shortcut cards with icons: "Nueva cotización", "Cotizaciones", "Dashboard", "Repositorio PDFs", "Ítems", "Proveedores".
Each card: red outline icon, title, one-line description in Spanish.
```

## Prompt 3: Dashboard

```
Create the "Dashboard" screen with the sidebar, "Dashboard" active.
Top right filters: month selector ("Mes") and year selector ("Año") with a "Filtrar" button.
Row of 5 metric cards: "Total cotizaciones", "Pendientes", "Aprobadas", "Adjudicadas", "Rechazadas", each with a number and a soft colored background.
Below, two columns:
- Left: table "Cotizaciones por vendedor" with columns Vendedor, Total, Pendientes, Aprobadas, Adjudicadas, Rechazadas, Monto (USD).
- Right: bar chart "Monto por categoría" and a small table with Categoría, Ítems cotizados, Cantidad, Monto.
Use red #99151B and gold #B89346 for charts. Do not write color names as text.
```

## Prompt 4: Listado de cotizaciones

```
Create the "Cotizaciones" list screen with the sidebar, "Cotizaciones" active.
Header: title "Cotizaciones", subtitle "FRECANVAL Cía. Ltda. · Los números no se eliminan; el correlativo continúa". Buttons on the right: green outline "Excel" and red "Nueva cotización".
Filter card: search input with magnifying glass ("Nro, cliente, RUC, proceso..."), select "Estado" (Todos, Pendiente, Aprobada, Rechazada, Adjudicada), select "Asesor / ventas", and a "Limpiar" button. Results update automatically while typing.
Table with 6 rows: Nro. (e.g. Q-2026-512), Fecha, Asesor, Cliente (with RUC below in small gray text), Proceso asociado, Total (USD), Estado (badges: Pendiente yellow, Aprobada blue, Rechazada red, Adjudicada green), Adjudicación, and an eye icon to view.
Adjudicated rows have a very light green background.
Pagination below: "Pág. 1 de 3 · 18 registros".
```

## Prompt 5: Nueva / editar cotización

```
Create the "Nueva cotización" screen with the sidebar.
IMPORTANT ORDER: the items section goes FIRST (top), and the quotation form goes BELOW it.

Top section, card "Ítems de la cotización": button "Agregar ítem", table with columns #, Ítem, Descripción (including the model), Und., Cantidad, Precio unitario, Subtotal, and edit/delete icons. Summary box on the right: Subtotal, IVA 15 %, Total (bold, red).

Below, the form in cards:
1. "Cliente": select "Cliente registrado" (autocomplete), and fields Razón social, RUC, Dirección, Ciudad, Teléfono, Email, Contacto, Cargo.
2. "Datos de la oferta": Proceso asociado, Presupuesto, and dropdowns Preventa responsable, Línea de negocio, Marca, Tipo de proyecto.
3. "Condiciones": Forma de facturación, Tiempo de entrega (default "90 días laborables"), Forma de pago (default "40% anticipo 60% saldo contra entrega"), Garantía ("3 Años"), Validez de la oferta ("30 Días"), Nota (textarea).
Bottom buttons: "Cancelar" (gold outline) and "Guardar cotización" (red).
```

## Prompt 6: Agregar ítem a la cotización

```
Create the "Agregar ítem" screen (or modal) for a quotation.
Header showing the quotation number "Q-2026-512" and the client name.
Field "Ítem del catálogo": searchable select with magnifying glass; when an item is selected, show a small info box with Marca, Modelo, Proveedor and Costo.
Fields in a grid: Cantidad, Unidad, Descripción, Modelo.
Card "Costos": Precio lista, Mano de obra, Movilización, Materiales de instalación, Otros, Margen (%) default 62.
Live calculation panel: Costo unitario, Precio unitario, Subtotal.
Buttons: "Cancelar" and "Guardar ítem".
```

## Prompt 7: Detalle de cotización

```
Create the quotation detail screen "Cotización Q-2026-512".
Header with status badge (Pendiente) and action buttons: "Editar", "Descargar PDF" (red), and a status group "Aprobar", "Rechazar", "Adjudicar".
Cards: client data, offer data, commercial conditions.
Items table with Subtotal, IVA 15 %, Total.
If adjudicated, show a green box with "Adjudicado a" and "Fecha de adjudicación".
```

## Prompt 8: PDF de la cotización

```
Create an A4 printable quotation document (PDF preview) for FRECANVAL Cía. Ltda.
Header: company logo on the left, "COTIZACIÓN Q-2026-512" and date on the right.
Client block: Razón social, RUC, Dirección, Ciudad, Contacto, Cargo.
Items table: Ítem, Descripción, Und., Cantidad, P. Unitario, Subtotal.
Totals box: Subtotal, IVA 15 %, TOTAL.
Conditions: Forma de pago, Tiempo de entrega, Garantía, Validez de la oferta, Nota.
Footer with a signature image area and the name of the sales advisor.
Elegant corporate style using dark red #99151B lines and headings.
```

## Prompt 9: Repositorio de PDFs

```
Create the "Repositorio de PDFs" screen with the sidebar, "PDFs" active.
Filter card: search with magnifying glass ("Nro o cliente") and a year selector.
Show results as a grid of 6 cards: PDF icon, quotation number, client, date, status badge and buttons "Ver" and "Descargar".
Pagination below.
```

## Prompt 10: Catálogo de ítems

```
Create the "Ítems" catalog screen with the sidebar, "Ítems" active.
Header: title with box icon "Ítems", subtitle "FRECANVAL Cía. Ltda. · Catálogo de productos / servicios", red button "Añadir ítem".
Filter card: search with magnifying glass ("Nombre, marca, modelo, proveedor..."), select "Línea / categoría", and "Limpiar" button. Results update automatically.
Table with 6 rows: Nombre (bold), Marca, Modelo, Und., Costo (USD), Categoría, Proveedor, edit/delete icons.
Pagination: "Pág. 1 de 2 · 10 registros".
```

## Prompt 11: Proveedores con filtro múltiple por ciudad

```
Create the "Proveedores" screen with the sidebar, "Proveedores" active.
Header: truck icon, title "Proveedores", subtitle "FRECANVAL Cía. Ltda. · Catálogo", red button "Añadir".
Filter card: search with magnifying glass ("Nombre, contacto, teléfono...") and a MULTI-SELECT city filter "Ciudades" shown as selectable chips (Quito, Guayaquil, Cuenca, Riobamba, Ambato), with "Limpiar" button.
Table with 6 rows: Nombre, Contacto, Teléfono, Ciudad (shown as a light badge), edit/delete icons.
Pagination below.
```

## Prompt 12: Formulario de proveedor (sirve de modelo para los demás formularios)

```
Create the "Nuevo proveedor" form screen with the sidebar.
Single white card with a two-column grid: Nombre, Contacto, Email, Teléfono, Ciudad, Dirección, Crédito, and a full-width Observaciones textarea.
Buttons: "Cancelar" (gold outline) and "Guardar" (red).
```

## Prompt 13: Cuadrillas / trabajadores

```
Create the "Cuadrillas / Trabajadores" screen, same layout as Proveedores.
Filter card: search ("Nombre, especialidad...") and multi-select city chips.
Table: Nombre, Especialidad, Teléfono, Ciudad (badge), edit/delete icons. Pagination of 6 rows.
```

## Prompt 14: Asistente IA

```
On the "Ítems" screen, show the AI assistant open: a floating chat window at the bottom right (320x420px), red header "Asistente Frecanval" with subtitle "Consulta precios y productos" and a close X.
Example conversation in Spanish:
User: "¿Cuánto cuesta el split de 12000 BTU?"
Bot: answer with product name, brand, cost and provider.
Bottom: rounded input "Escribe tu mensaje..." and red "Enviar" button.
```

## Prompt 15 (propuesta para validar): Jerarquía de categorías

Esta pantalla es solo una **propuesta para validar** con Frecanval antes de programarla o cambiar la base de datos.

```
Create a PROPOSAL screen "Catálogo por jerarquía" with the sidebar.
A left-to-right column browser (like macOS Finder columns):
Column 1 "Categoría / Línea" (list with item counts), Column 2 "Subgrupo" (filtered by the selected category), Column 3 "Ítems" (filtered by the selected subgroup).
A breadcrumb at the top: "Climatización › Split › Split 12000 BTU".
A search bar with magnifying glass that filters all columns.
Each column has a small "+" button to add a new element, and items can be dragged to move them to another subgroup.
Right panel showing the selected item details.
```

---

## Prompt Figma Make: unir las pantallas en un prototipo con clics

Úsalo en Figma, después de pegar las pantallas exportadas desde Stitch.

```
Turn these FRECANVAL screens into a clickable prototype in Spanish:
- Login "Ingresar" button → Inicio.
- Sidebar links navigate to: Inicio, Dashboard, Cotizaciones, PDFs, Ítems, Categorías, Proveedores, Cuadrillas, Listas.
- Cotizaciones "Nueva cotización" → Nueva cotización screen.
- Nueva cotización "Agregar ítem" → Agregar ítem screen; "Guardar ítem" → back to Nueva cotización with the item in the table.
- "Guardar cotización" → Detalle de cotización.
- Detalle "Descargar PDF" → PDF preview.
- Proveedores "Añadir" → Nuevo proveedor form; "Guardar" → back to Proveedores.
- Floating red chat button opens and closes the AI assistant window.
Keep the existing design system: red #99151B, gold #B89346, Inter font.
```
