from django.db import migrations


DROP_LEGACY_TABLES = """
DO $frecanval$
DECLARE
    legacy_tables CONSTANT text[] := ARRAY[
        'categoria',
        'cliente',
        'cotizacion',
        'cuadrilla',
        'detalle_cotizacion',
        'item',
        'opcion_lista',
        'proveedor',
        'usuario'
    ];
    table_name text;
    relation_oid oid;
    relation_kind text;
    target_oids oid[] := ARRAY[]::oid[];
    row_count bigint;
    external_fk text;
    qualified_tables text;
BEGIN
    FOREACH table_name IN ARRAY legacy_tables LOOP
        SELECT relation.oid, relation.relkind::text
        INTO relation_oid, relation_kind
        FROM pg_class AS relation
        JOIN pg_namespace AS namespace ON namespace.oid = relation.relnamespace
        WHERE namespace.nspname = current_schema()
          AND relation.relname = table_name;

        IF FOUND THEN
            IF relation_kind <> 'r' THEN
                RAISE EXCEPTION
                    'La tabla heredada % no es una tabla ordinaria; no se elimina.',
                    table_name;
            END IF;

            EXECUTE format(
                'LOCK TABLE %I.%I IN ACCESS EXCLUSIVE MODE',
                current_schema(),
                table_name
            );
            target_oids := array_append(target_oids, relation_oid);
        END IF;
    END LOOP;

    FOREACH table_name IN ARRAY legacy_tables LOOP
        IF to_regclass(format('%I.%I', current_schema(), table_name)) IS NOT NULL THEN
            EXECUTE format(
                'SELECT count(*) FROM %I.%I',
                current_schema(),
                table_name
            )
            INTO row_count;

            IF row_count <> 0 THEN
                RAISE EXCEPTION
                    'La tabla heredada % contiene % filas; se cancela la eliminación.',
                    table_name,
                    row_count;
            END IF;
        END IF;
    END LOOP;

    SELECT format('%I.%I (%I)', source_namespace.nspname, source_table.relname, constraint_row.conname)
    INTO external_fk
    FROM pg_constraint AS constraint_row
    JOIN pg_class AS source_table ON source_table.oid = constraint_row.conrelid
    JOIN pg_namespace AS source_namespace ON source_namespace.oid = source_table.relnamespace
    WHERE constraint_row.contype = 'f'
      AND constraint_row.confrelid = ANY(target_oids)
      AND constraint_row.conrelid <> ALL(target_oids)
    LIMIT 1;

    IF FOUND THEN
        RAISE EXCEPTION
            'Una clave foránea externa (%) referencia una tabla heredada; no se elimina.',
            external_fk;
    END IF;

    SELECT string_agg(
        format('%I.%I', namespace.nspname, relation.relname),
        ', ' ORDER BY relation.relname
    )
    INTO qualified_tables
    FROM unnest(legacy_tables) AS requested(table_name)
    JOIN pg_class AS relation ON relation.relname = requested.table_name
    JOIN pg_namespace AS namespace ON namespace.oid = relation.relnamespace
    WHERE namespace.nspname = current_schema()
      AND relation.relkind = 'r';

    IF qualified_tables IS NOT NULL THEN
        EXECUTE 'DROP TABLE ' || qualified_tables || ' RESTRICT';
    END IF;
END;
$frecanval$;
"""


class Migration(migrations.Migration):
    """Drop empty, externally-created legacy tables after guarded PostgreSQL checks.

    This migration is intentionally irreversible: the original schema is not
    represented in Django's migration history and may differ between databases.
    Recreating guessed legacy tables would not safely restore their original
    constraints, indexes, or other database-specific objects.
    """

    dependencies = [
        ('autenticacion', '0003_alter_usuario_rol'),
        ('catalogos', '0005_categoria_uq_categoria_nombre_normalizado_and_more'),
        ('cotizaciones', '0007_cifrar_ruc_cliente'),
    ]

    operations = [
        migrations.RunSQL(sql=DROP_LEGACY_TABLES),
    ]
