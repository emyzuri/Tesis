/*==============================================================*/
/* DBMS name:      PostgreSQL 9.x / 12 / 15 / 16                */
/* Created on:     FRECANVAL 3FN (negocio + sistema)            */
/* Archivo:        schema_powerdesigner.sql                     */
/*==============================================================*/
/*                                                              */
/*  Como abrirlo en SAP PowerDesigner (para que salgan las     */
/*  lineas de referencia entre tablas):                         */
/*                                                              */
/*  1) File > Reverse Engineer > Database...                    */
/*  2) DBMS: PostgreSQL 9.x, 12, 15 o 16 (el mas cercano)      */
/*  3) Using script file -> este archivo                        */
/*  4) En Options / Selection marca:                            */
/*       - Tables                                               */
/*       - Primary keys                                         */
/*       - Foreign keys   <- obligatorio para las referencias   */
/*       - Alternate keys                                       */
/*       - Indexes                                              */
/*       - Triggers (si aparece)                                */
/*  5) Selecciona los esquemas NEGOCIO y SISTEMA                */
/*                                                              */
/*  Este script usa el formato que PowerDesigner genera        */
/*  (CREATE TABLE sin FK + ALTER TABLE ADD CONSTRAINT).        */
/*  Las FK van al final, cuando todas las tablas ya existen.   */
/*==============================================================*/

create schema negocio;
create schema sistema;

/*==============================================================*/
/* Table: pais                                                  */
/*==============================================================*/
create table negocio.pais (
   id_pais              INT4                 not null,
   nombre_pais          VARCHAR(100)         not null,
   codigo_iso           CHAR(2)              not null,
   constraint PK_PAIS primary key (id_pais),
   constraint UQ_PAIS_NOMBRE unique (nombre_pais),
   constraint UQ_PAIS_ISO unique (codigo_iso)
);

/*==============================================================*/
/* Table: division                                              */
/*==============================================================*/
create table negocio.division (
   id_division          INT4                 not null,
   nombre_division      VARCHAR(100)         not null,
   tipo_division        VARCHAR(20)          not null default 'PROVINCIA',
   id_pais              INT4                 not null,
   constraint PK_DIVISION primary key (id_division),
   constraint UQ_DIVISION_PAIS_NOMBRE unique (id_pais, nombre_division),
   constraint CK_DIVISION_TIPO check (tipo_division in ('PROVINCIA','ESTADO','DEPARTAMENTO','REGION'))
);

/*==============================================================*/
/* Table: ciudad                                                */
/*==============================================================*/
create table negocio.ciudad (
   id_ciudad            INT4                 not null,
   nombre_ciudad        VARCHAR(100)         not null,
   id_division          INT4                 not null,
   constraint PK_CIUDAD primary key (id_ciudad),
   constraint UQ_CIUDAD_DIVISION_NOMBRE unique (id_division, nombre_ciudad)
);

/*==============================================================*/
/* Table: marca                                                 */
/*==============================================================*/
create table negocio.marca (
   id                   INT8                 not null,
   nombre               VARCHAR(100)         not null,
   constraint PK_MARCA primary key (id),
   constraint UQ_MARCA_NOMBRE unique (nombre)
);

/*==============================================================*/
/* Table: modelo                                                */
/*==============================================================*/
create table negocio.modelo (
   id                   INT8                 not null,
   marca_id             INT8                 not null,
   nombre               VARCHAR(100)         not null,
   constraint PK_MODELO primary key (id),
   constraint UQ_MODELO_MARCA_NOMBRE unique (marca_id, nombre)
);

/*==============================================================*/
/* Table: unidad_medida                                         */
/*==============================================================*/
create table negocio.unidad_medida (
   id                   INT8                 not null,
   codigo               VARCHAR(20)          not null,
   nombre               VARCHAR(50)          not null,
   constraint PK_UNIDAD_MEDIDA primary key (id),
   constraint UQ_UNIDAD_CODIGO unique (codigo)
);

/*==============================================================*/
/* Table: rol                                                   */
/*==============================================================*/
create table negocio.rol (
   id                   INT8                 not null,
   codigo               VARCHAR(20)          not null,
   nombre               VARCHAR(50)          not null,
   descripcion          VARCHAR(255)         not null default '',
   constraint PK_ROL primary key (id),
   constraint UQ_ROL_CODIGO unique (codigo)
);

/*==============================================================*/
/* Table: autenticacion_usuario                                 */
/*==============================================================*/
create table negocio.autenticacion_usuario (
   id                   INT8                 not null,
   password             VARCHAR(128)         not null,
   last_login           TIMESTAMP            null,
   is_superuser         BOOL                 not null default FALSE,
   username             VARCHAR(150)         not null,
   first_name           VARCHAR(150)         not null default '',
   last_name            VARCHAR(150)         not null default '',
   email                VARCHAR(254)         not null default '',
   is_staff             BOOL                 not null default FALSE,
   is_active            BOOL                 not null default TRUE,
   date_joined          TIMESTAMP            not null,
   rol_id               INT8                 not null,
   constraint PK_USUARIO primary key (id),
   constraint UQ_USUARIO_USERNAME unique (username)
);

/*==============================================================*/
/* Table: historial_rol                                         */
/*==============================================================*/
create table negocio.historial_rol (
   id                   INT8                 not null,
   fecha_activacion     TIMESTAMP            not null,
   fecha_baja           TIMESTAMP            null,
   usuario_id           INT8                 not null,
   rol_id               INT8                 not null,
   constraint PK_HISTORIAL_ROL primary key (id),
   constraint CK_HISTORIAL_ROL_FECHAS check (fecha_baja is null or fecha_baja > fecha_activacion)
);

/*==============================================================*/
/* Table: catalogos_categoria                                   */
/*==============================================================*/
create table negocio.catalogos_categoria (
   id                   INT8                 not null,
   nombre               VARCHAR(100)         not null,
   constraint PK_CATEGORIA primary key (id),
   constraint UQ_CATEGORIA_NOMBRE unique (nombre)
);

/*==============================================================*/
/* Table: catalogos_proveedor                                   */
/*==============================================================*/
create table negocio.catalogos_proveedor (
   id                   INT8                 not null,
   nombre_proveedor     VARCHAR(150)         not null,
   contacto_proveedor   VARCHAR(100)         not null default '',
   email_proveedor      VARCHAR(254)         not null default '',
   identificacion_fiscal VARCHAR(40)         not null default '',
   telefono_proveedor   VARCHAR(40)          not null default '',
   direccion_proveedor  VARCHAR(255)         not null default '',
   observaciones_proveedor TEXT              not null default '',
   calificacion         INT2                 not null default 2,
   id_pais              INT4                 null,
   id_division          INT4                 null,
   id_ciudad            INT4                 null,
   constraint PK_PROVEEDOR primary key (id),
   constraint UQ_PROVEEDOR_NOMBRE unique (nombre_proveedor),
   constraint CK_PROVEEDOR_CALIFICACION check (calificacion between 1 and 3)
);

/*==============================================================*/
/* Table: historial_proveedor                                   */
/*==============================================================*/
create table negocio.historial_proveedor (
   id                   INT8                 not null,
   fecha_activacion     TIMESTAMP            not null,
   fecha_baja           TIMESTAMP            null,
   proveedor_id         INT8                 not null,
   constraint PK_HISTORIAL_PROVEEDOR primary key (id),
   constraint CK_HISTORIAL_PROVEEDOR_FECHAS check (fecha_baja is null or fecha_baja > fecha_activacion)
);

/*==============================================================*/
/* Table: catalogos_item                                        */
/*==============================================================*/
create table negocio.catalogos_item (
   id                   INT8                 not null,
   nombre_item          VARCHAR(200)         not null,
   descripcion_item     TEXT                 not null default '',
   costo_item           NUMERIC(10,2)        not null,
   stock_item           INT4                 not null default 0,
   observaciones_item   TEXT                 null,
   proveedor_id         INT8                 not null,
   categoria_id         INT8                 null,
   modelo_id            INT8                 null,
   unidad_id            INT8                 null,
   constraint PK_ITEM primary key (id),
   constraint CK_ITEM_COSTO check (costo_item >= 0),
   constraint CK_ITEM_STOCK check (stock_item >= 0)
);

/*==============================================================*/
/* Table: historial_item                                        */
/*==============================================================*/
create table negocio.historial_item (
   id                   INT8                 not null,
   fecha_activacion     TIMESTAMP            not null,
   fecha_baja           TIMESTAMP            null,
   item_id              INT8                 not null,
   constraint PK_HISTORIAL_ITEM primary key (id),
   constraint CK_HISTORIAL_ITEM_FECHAS check (fecha_baja is null or fecha_baja > fecha_activacion)
);

/*==============================================================*/
/* Table: catalogos_cuadrilla                                   */
/*==============================================================*/
create table negocio.catalogos_cuadrilla (
   id                   INT8                 not null,
   nombre               VARCHAR(150)         not null,
   especialidad         VARCHAR(120)         not null default '',
   factura              VARCHAR(40)          not null default '',
   telefono             VARCHAR(40)          not null default '',
   direccion            VARCHAR(255)         not null default '',
   observaciones        TEXT                 not null default '',
   id_ciudad            INT4                 null,
   constraint PK_CUADRILLA primary key (id),
   constraint UQ_CUADRILLA_NOMBRE unique (nombre)
);

/*==============================================================*/
/* Table: cotizaciones_cliente                                  */
/*==============================================================*/
create table negocio.cotizaciones_cliente (
   id                   INT8                 not null,
   razon_social         VARCHAR(150)         not null,
   ruc                  VARCHAR(40)          not null,
   direccion            VARCHAR(255)         not null default '',
   telefono             VARCHAR(40)          not null default '',
   email                VARCHAR(254)         not null default '',
   fecha_creacion       TIMESTAMP            not null,
   estado_cliente       VARCHAR(20)          not null default 'ACTIVO',
   id_pais              INT4                 null,
   id_ciudad            INT4                 null,
   constraint PK_CLIENTE primary key (id),
   constraint UQ_CLIENTE_RUC unique (ruc),
   constraint CK_CLIENTE_ESTADO check (estado_cliente in ('ACTIVO','INACTIVO'))
);

/*==============================================================*/
/* Table: cotizaciones_cotizacion                               */
/*==============================================================*/
create table negocio.cotizaciones_cotizacion (
   id                   INT8                 not null,
   numero_cotizacion    VARCHAR(30)          not null default '',
   fecha_creacion       TIMESTAMP            not null,
   estado_cotizacion    VARCHAR(20)          not null default 'PENDIENTE',
   asesor_id            INT8                 not null,
   cliente_id           INT8                 not null,
   descripcion_proceso  VARCHAR(255)         not null default '',
   numero_contrato      VARCHAR(100)         not null default '',
   tiempo_entrega       VARCHAR(100)         not null default '90 dias laborables',
   garantia             VARCHAR(100)         not null default '3 Anos',
   validez_oferta       VARCHAR(50)          not null default '30 Dias',
   nota                 TEXT                 not null default '',
   observaciones        TEXT                 null,
   adjudicado_a         VARCHAR(150)         not null default '',
   fecha_adjudicacion   TIMESTAMP            null,
   archivo_pdf          VARCHAR(100)         null,
   subtotal             NUMERIC(12,2)        not null default 0,
   iva                  NUMERIC(12,2)        not null default 0,
   total                NUMERIC(12,2)        not null default 0,
   constraint PK_COTIZACION primary key (id),
   constraint CK_COTIZACION_ESTADO check (estado_cotizacion in ('PENDIENTE','APROBADA','RECHAZADA','ADJUDICADA')),
   constraint CK_COTIZACION_ADJUDICACION check (
      (adjudicado_a = '' and fecha_adjudicacion is null)
      or (adjudicado_a <> '' and fecha_adjudicacion is not null)
   )
);

/*==============================================================*/
/* Table: cotizaciones_detallecotizacion                        */
/*==============================================================*/
create table negocio.cotizaciones_detallecotizacion (
   id                   INT8                 not null,
   cotizacion_id        INT8                 not null,
   item_id              INT8                 not null,
   cuadrilla_id         INT8                 null,
   orden                INT4                 not null default 1,
   cantidad             INT4                 not null,
   precio_lista         NUMERIC(10,2)        not null default 0,
   mano_obra            NUMERIC(10,2)        not null default 0,
   movilizacion         NUMERIC(10,2)        not null default 0,
   materiales_instalacion NUMERIC(10,2)      not null default 0,
   otros                NUMERIC(10,2)        not null default 0,
   margen               NUMERIC(5,2)         not null default 0.62,
   precio_unitario      NUMERIC(10,2)        not null,
   subtotal             NUMERIC(12,2)        not null default 0,
   constraint PK_DETALLE_COTIZACION primary key (id),
   constraint UQ_DETALLE_ORDEN unique (cotizacion_id, orden),
   constraint CK_DETALLE_CANTIDAD_MIN check (cantidad >= 1),
   constraint CK_DETALLE_CANTIDAD_MAX check (cantidad <= 1000),
   constraint CK_DETALLE_PRECIO_LISTA check (precio_lista >= 0),
   constraint CK_DETALLE_MANO_OBRA check (mano_obra >= 0),
   constraint CK_DETALLE_MOVILIZACION check (movilizacion >= 0),
   constraint CK_DETALLE_MATERIALES check (materiales_instalacion >= 0),
   constraint CK_DETALLE_OTROS check (otros >= 0),
   constraint CK_DETALLE_MARGEN check (margen >= 0)
);

/*==============================================================*/
/* Table: django_content_type                                   */
/*==============================================================*/
create table sistema.django_content_type (
   id                   INT4                 not null,
   app_label            VARCHAR(100)         not null,
   model                VARCHAR(100)         not null,
   constraint PK_DJANGO_CONTENT_TYPE primary key (id),
   constraint UQ_CONTENT_TYPE unique (app_label, model)
);

/*==============================================================*/
/* Table: auth_group                                            */
/*==============================================================*/
create table sistema.auth_group (
   id                   INT4                 not null,
   name                 VARCHAR(150)         not null,
   constraint PK_AUTH_GROUP primary key (id),
   constraint UQ_AUTH_GROUP_NAME unique (name)
);

/*==============================================================*/
/* Table: auth_permission                                       */
/*==============================================================*/
create table sistema.auth_permission (
   id                   INT4                 not null,
   name                 VARCHAR(255)         not null,
   content_type_id      INT4                 not null,
   codename             VARCHAR(100)         not null,
   constraint PK_AUTH_PERMISSION primary key (id),
   constraint UQ_PERMISSION_CT_CODE unique (content_type_id, codename)
);

/*==============================================================*/
/* Table: auth_group_permissions                                */
/*==============================================================*/
create table sistema.auth_group_permissions (
   id                   INT8                 not null,
   group_id             INT4                 not null,
   permission_id        INT4                 not null,
   constraint PK_AUTH_GROUP_PERMISSIONS primary key (id),
   constraint UQ_GROUP_PERMISSION unique (group_id, permission_id)
);

/*==============================================================*/
/* Table: autenticacion_usuario_groups                          */
/*==============================================================*/
create table sistema.autenticacion_usuario_groups (
   id                   INT8                 not null,
   usuario_id           INT8                 not null,
   group_id             INT4                 not null,
   constraint PK_USUARIO_GROUPS primary key (id),
   constraint UQ_USUARIO_GROUP unique (usuario_id, group_id)
);

/*==============================================================*/
/* Table: autenticacion_usuario_user_permissions                */
/*==============================================================*/
create table sistema.autenticacion_usuario_user_permissions (
   id                   INT8                 not null,
   usuario_id           INT8                 not null,
   permission_id        INT4                 not null,
   constraint PK_USUARIO_PERMS primary key (id),
   constraint UQ_USUARIO_PERM unique (usuario_id, permission_id)
);

/*==============================================================*/
/* Table: django_admin_log                                      */
/*==============================================================*/
create table sistema.django_admin_log (
   id                   INT4                 not null,
   action_time          TIMESTAMP            not null,
   object_id            TEXT                 null,
   object_repr          VARCHAR(200)         not null,
   action_flag          INT2                 not null,
   change_message       TEXT                 not null default '',
   content_type_id      INT4                 null,
   user_id              INT8                 not null,
   constraint PK_DJANGO_ADMIN_LOG primary key (id),
   constraint CK_ADMIN_LOG_FLAG check (action_flag >= 0)
);

/*==============================================================*/
/* Table: django_migrations                                     */
/*==============================================================*/
create table sistema.django_migrations (
   id                   INT8                 not null,
   app                  VARCHAR(255)         not null,
   name                 VARCHAR(255)         not null,
   applied              TIMESTAMP            not null,
   constraint PK_DJANGO_MIGRATIONS primary key (id)
);

/*==============================================================*/
/* Table: django_session                                        */
/*==============================================================*/
create table sistema.django_session (
   session_key          VARCHAR(40)          not null,
   session_data         TEXT                 not null,
   expire_date          TIMESTAMP            not null,
   constraint PK_DJANGO_SESSION primary key (session_key)
);

/*==============================================================*/
/* Referencias (FOREIGN KEY) — formato nativo PowerDesigner     */
/* Deben ir DESPUES de todos los CREATE TABLE.                  */
/*==============================================================*/

alter table negocio.division
   add constraint FK_DIVISION_PAIS foreign key (id_pais)
      references negocio.pais (id_pais)
      on delete restrict on update restrict;

alter table negocio.ciudad
   add constraint FK_CIUDAD_DIVISION foreign key (id_division)
      references negocio.division (id_division)
      on delete restrict on update restrict;

alter table negocio.modelo
   add constraint FK_MODELO_MARCA foreign key (marca_id)
      references negocio.marca (id)
      on delete restrict on update restrict;

alter table negocio.autenticacion_usuario
   add constraint FK_USUARIO_ROL foreign key (rol_id)
      references negocio.rol (id)
      on delete restrict on update restrict;

alter table negocio.historial_rol
   add constraint FK_HISTROL_USUARIO foreign key (usuario_id)
      references negocio.autenticacion_usuario (id)
      on delete cascade on update restrict;

alter table negocio.historial_rol
   add constraint FK_HISTROL_ROL foreign key (rol_id)
      references negocio.rol (id)
      on delete restrict on update restrict;

alter table negocio.catalogos_proveedor
   add constraint FK_PROVEEDOR_PAIS foreign key (id_pais)
      references negocio.pais (id_pais)
      on delete restrict on update restrict;

alter table negocio.catalogos_proveedor
   add constraint FK_PROVEEDOR_DIVISION foreign key (id_division)
      references negocio.division (id_division)
      on delete set null on update restrict;

alter table negocio.catalogos_proveedor
   add constraint FK_PROVEEDOR_CIUDAD foreign key (id_ciudad)
      references negocio.ciudad (id_ciudad)
      on delete set null on update restrict;

alter table negocio.historial_proveedor
   add constraint FK_HISTPROV_PROVEEDOR foreign key (proveedor_id)
      references negocio.catalogos_proveedor (id)
      on delete cascade on update restrict;

alter table negocio.catalogos_item
   add constraint FK_ITEM_PROVEEDOR foreign key (proveedor_id)
      references negocio.catalogos_proveedor (id)
      on delete restrict on update restrict;

alter table negocio.catalogos_item
   add constraint FK_ITEM_CATEGORIA foreign key (categoria_id)
      references negocio.catalogos_categoria (id)
      on delete set null on update restrict;

alter table negocio.catalogos_item
   add constraint FK_ITEM_MODELO foreign key (modelo_id)
      references negocio.modelo (id)
      on delete set null on update restrict;

alter table negocio.catalogos_item
   add constraint FK_ITEM_UNIDAD foreign key (unidad_id)
      references negocio.unidad_medida (id)
      on delete restrict on update restrict;

alter table negocio.historial_item
   add constraint FK_HISTITEM_ITEM foreign key (item_id)
      references negocio.catalogos_item (id)
      on delete cascade on update restrict;

alter table negocio.catalogos_cuadrilla
   add constraint FK_CUADRILLA_CIUDAD foreign key (id_ciudad)
      references negocio.ciudad (id_ciudad)
      on delete set null on update restrict;

alter table negocio.cotizaciones_cliente
   add constraint FK_CLIENTE_PAIS foreign key (id_pais)
      references negocio.pais (id_pais)
      on delete restrict on update restrict;

alter table negocio.cotizaciones_cliente
   add constraint FK_CLIENTE_CIUDAD foreign key (id_ciudad)
      references negocio.ciudad (id_ciudad)
      on delete set null on update restrict;

alter table negocio.cotizaciones_cotizacion
   add constraint FK_COTIZACION_ASESOR foreign key (asesor_id)
      references negocio.autenticacion_usuario (id)
      on delete restrict on update restrict;

alter table negocio.cotizaciones_cotizacion
   add constraint FK_COTIZACION_CLIENTE foreign key (cliente_id)
      references negocio.cotizaciones_cliente (id)
      on delete restrict on update restrict;

alter table negocio.cotizaciones_detallecotizacion
   add constraint FK_DETALLE_COTIZACION foreign key (cotizacion_id)
      references negocio.cotizaciones_cotizacion (id)
      on delete cascade on update restrict;

alter table negocio.cotizaciones_detallecotizacion
   add constraint FK_DETALLE_ITEM foreign key (item_id)
      references negocio.catalogos_item (id)
      on delete restrict on update restrict;

alter table negocio.cotizaciones_detallecotizacion
   add constraint FK_DETALLE_CUADRILLA foreign key (cuadrilla_id)
      references negocio.catalogos_cuadrilla (id)
      on delete set null on update restrict;

alter table sistema.auth_permission
   add constraint FK_PERMISSION_CT foreign key (content_type_id)
      references sistema.django_content_type (id)
      on delete restrict on update restrict;

alter table sistema.auth_group_permissions
   add constraint FK_AGP_GROUP foreign key (group_id)
      references sistema.auth_group (id)
      on delete restrict on update restrict;

alter table sistema.auth_group_permissions
   add constraint FK_AGP_PERM foreign key (permission_id)
      references sistema.auth_permission (id)
      on delete restrict on update restrict;

alter table sistema.autenticacion_usuario_groups
   add constraint FK_UG_USUARIO foreign key (usuario_id)
      references negocio.autenticacion_usuario (id)
      on delete restrict on update restrict;

alter table sistema.autenticacion_usuario_groups
   add constraint FK_UG_GROUP foreign key (group_id)
      references sistema.auth_group (id)
      on delete restrict on update restrict;

alter table sistema.autenticacion_usuario_user_permissions
   add constraint FK_UP_USUARIO foreign key (usuario_id)
      references negocio.autenticacion_usuario (id)
      on delete restrict on update restrict;

alter table sistema.autenticacion_usuario_user_permissions
   add constraint FK_UP_PERM foreign key (permission_id)
      references sistema.auth_permission (id)
      on delete restrict on update restrict;

alter table sistema.django_admin_log
   add constraint FK_ADMINLOG_CT foreign key (content_type_id)
      references sistema.django_content_type (id)
      on delete restrict on update restrict;

alter table sistema.django_admin_log
   add constraint FK_ADMINLOG_USER foreign key (user_id)
      references negocio.autenticacion_usuario (id)
      on delete restrict on update restrict;
