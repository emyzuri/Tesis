from decimal import Decimal
from types import SimpleNamespace

from django.core.exceptions import ImproperlyConfigured
from django.db import connection
from django.test import Client, SimpleTestCase, TestCase, override_settings
from django.urls import reverse

from autenticacion.models import Usuario
from catalogos.models import Item, Proveedor
from .fields import EncryptedCharField
from .costing import preparar_resumen_costos
from .models import Cliente, Cotizacion, DetalleCotizacion
from .utils import cifrar, descifrar, huella_ruc


class CostingCalculationTests(SimpleTestCase):
    def test_import_costs_are_allocated_by_list_value_and_do_not_change_sale_price(self):
        cotizacion = SimpleNamespace(
            costo_importacion=Decimal('100.00'),
            costo_nacionalizacion=Decimal('50.00'),
            subtotal=Decimal('800.00'),
        )
        detalles = [
            SimpleNamespace(
                precio_lista=Decimal('100.00'),
                cantidad=2,
                costo_unitario=Decimal('105.00'),
            ),
            SimpleNamespace(
                precio_lista=Decimal('50.00'),
                cantidad=3,
                costo_unitario=Decimal('53.00'),
            ),
        ]

        resumen = preparar_resumen_costos(cotizacion, detalles)

        self.assertEqual(detalles[0].importacion_asignada, Decimal('57.14'))
        self.assertEqual(detalles[1].importacion_asignada, Decimal('42.86'))
        self.assertEqual(detalles[0].nacionalizacion_asignada, Decimal('28.57'))
        self.assertEqual(detalles[1].nacionalizacion_asignada, Decimal('21.43'))
        self.assertEqual(resumen['total_compras_ecuador'], Decimal('519.00'))
        self.assertEqual(resumen['utilidad_bruta'], Decimal('281.00'))
        self.assertEqual(resumen['margen_real'], Decimal('35.13'))

    def test_zero_list_value_falls_back_to_quantity_weights(self):
        cotizacion = SimpleNamespace(
            costo_importacion=Decimal('40.00'),
            costo_nacionalizacion=Decimal('0.00'),
            subtotal=Decimal('100.00'),
        )
        detalles = [
            SimpleNamespace(
                precio_lista=Decimal('0.00'),
                cantidad=1,
                costo_unitario=Decimal('0.00'),
            ),
            SimpleNamespace(
                precio_lista=Decimal('0.00'),
                cantidad=3,
                costo_unitario=Decimal('0.00'),
            ),
        ]

        preparar_resumen_costos(cotizacion, detalles)

        self.assertEqual(detalles[0].importacion_asignada, Decimal('10.00'))
        self.assertEqual(detalles[1].importacion_asignada, Decimal('30.00'))

    def test_rounding_remainder_is_distributed_without_negative_allocations(self):
        cotizacion = SimpleNamespace(
            costo_importacion=Decimal('0.02'),
            costo_nacionalizacion=Decimal('0.00'),
            subtotal=Decimal('0.04'),
        )
        detalles = [
            SimpleNamespace(
                precio_lista=Decimal('1.00'),
                cantidad=1,
                costo_unitario=Decimal('0.00'),
            )
            for _ in range(4)
        ]

        preparar_resumen_costos(cotizacion, detalles)

        asignaciones = [detalle.importacion_asignada for detalle in detalles]
        self.assertEqual(sum(asignaciones), Decimal('0.02'))
        self.assertEqual(asignaciones, [Decimal('0.01'), Decimal('0.01'), Decimal('0.00'), Decimal('0.00')])


@override_settings(FERNET_KEY='AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=')
class EncryptedPhoneTests(SimpleTestCase):
    def test_phone_round_trips(self):
        encrypted = cifrar('0991234567')

        self.assertNotEqual(encrypted, '0991234567')
        self.assertEqual(descifrar(encrypted), '0991234567')

    def test_encrypted_field_encrypts_on_write_and_decrypts_on_read(self):
        field = EncryptedCharField(max_length=255)

        encrypted = field.get_prep_value('0991234567')

        self.assertTrue(encrypted.startswith('gAAAA'))
        self.assertEqual(field.from_db_value(encrypted, None, None), '0991234567')

    def test_encrypted_field_preserves_blank_values(self):
        field = EncryptedCharField(max_length=255, blank=True)

        self.assertEqual(field.get_prep_value(''), '')
        self.assertEqual(field.from_db_value('', None, None), '')

    @override_settings(FERNET_KEY='')
    def test_missing_key_fails_explicitly(self):
        with self.assertRaises(ImproperlyConfigured):
            cifrar('0991234567')


@override_settings(FERNET_KEY='AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=')
class EncryptedClientRucTests(TestCase):
    def test_ruc_is_encrypted_and_fingerprint_supports_exact_lookup(self):
        cliente = Cliente.objects.create(
            razon_social='Cliente de prueba',
            ruc='1792148573001',
        )

        with connection.cursor() as cursor:
            cursor.execute(
                'SELECT ruc FROM cotizaciones_cliente WHERE id = %s',
                [cliente.pk],
            )
            stored_ruc = cursor.fetchone()[0]

        self.assertNotEqual(stored_ruc, '1792148573001')
        self.assertTrue(stored_ruc.startswith('gAAAA'))
        self.assertEqual(cliente.ruc_fingerprint, huella_ruc('1792148573001'))
        self.assertEqual(
            Cliente.objects.get(ruc_fingerprint=huella_ruc('1792148573001')).ruc,
            '1792148573001',
        )

    def test_ruc_fingerprint_is_updated_when_ruc_changes(self):
        cliente = Cliente.objects.create(
            razon_social='Cliente de prueba',
            ruc='1792148573001',
        )
        cliente.ruc = '0992876543001'
        cliente.save(update_fields=['ruc'])

        self.assertFalse(
            Cliente.objects.filter(
                ruc_fingerprint=huella_ruc('1792148573001'),
            ).exists()
        )
        self.assertEqual(
            Cliente.objects.get(ruc_fingerprint=huella_ruc('0992876543001')).ruc,
            '0992876543001',
        )


class CostSheetViewTests(TestCase):
    def setUp(self):
        self.usuario = Usuario.objects.create_user(
            username='asesor-costos',
            password='test-password',
            rol=Usuario.Rol.ASESOR,
        )
        self.proveedor = Proveedor.objects.create(nombre='Proveedor de prueba')
        self.item = Item.objects.create(
            nombre='Equipo',
            unidad='u.',
            costo=Decimal('100.00'),
            proveedor=self.proveedor,
        )
        self.cotizacion = Cotizacion.objects.create(
            asesor=self.usuario,
            cliente_nombre='Cliente de prueba',
            costo_importacion=Decimal('0.00'),
            costo_nacionalizacion=Decimal('0.00'),
        )
        detalle = DetalleCotizacion(
            cotizacion=self.cotizacion,
            item=self.item,
            cantidad=2,
            precio_lista=Decimal('100.00'),
            mano_obra=Decimal('5.00'),
            materiales_instalacion=Decimal('2.00'),
            margen=Decimal('0.62'),
            precio_unitario=Decimal('0.00'),
        )
        detalle.recalcular()
        detalle.save()
        self.cotizacion.refresh_from_db()
        self.client = Client()
        self.client.force_login(self.usuario)

    def test_cost_list_and_sheet_render(self):
        list_response = self.client.get(reverse('lista_costos'))
        sheet_response = self.client.get(
            reverse('hoja_costos', kwargs={'pk': self.cotizacion.pk}),
        )
        detail_response = self.client.get(
            reverse('detalle_cotizacion', kwargs={'pk': self.cotizacion.pk}),
        )

        self.assertEqual(list_response.status_code, 200)
        self.assertEqual(sheet_response.status_code, 200)
        self.assertEqual(detail_response.status_code, 200)
        self.assertContains(list_response, 'Ingresar nuevo costo')
        self.assertContains(
            list_response,
            f'href="{reverse("ingresar_costo")}"',
        )
        self.assertNotContains(list_response, 'modalNuevoCosto')
        self.assertContains(list_response, 'Ver costos')
        self.assertContains(sheet_response, 'Ingresar nuevo costo')
        self.assertContains(sheet_response, 'Editar producto')
        self.assertContains(sheet_response, 'Eliminar')
        self.assertContains(sheet_response, 'Costo unit. Ecuador')
        self.assertContains(detail_response, 'Registrar un nuevo ítem en el catálogo')
        self.assertContains(detail_response, 'Datos del nuevo ítem')
        self.assertEqual(
            sheet_response.context['resumen_costos']['total_compras_ecuador'],
            Decimal('214.00'),
        )

    def test_direct_cost_entry_page_adds_selected_catalog_item(self):
        response = self.client.get(reverse('ingresar_costo'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Guardar costo')
        self.assertContains(response, 'Registrar un nuevo ítem en el catálogo')

        response = self.client.post(
            reverse('ingresar_costo'),
            {
                'cotizacion': str(self.cotizacion.pk),
                'detalle-item': str(self.item.pk),
                'detalle-cantidad': '1',
                'detalle-unidad': 'u.',
                'detalle-preventa_responsable': '',
                'detalle-linea_negocio': '',
                'detalle-marca': '',
                'detalle-tipo_proyecto': '',
                'detalle-mano_obra': '0.00',
                'detalle-movilizacion': '0.00',
                'detalle-materiales_instalacion': '0.00',
                'detalle-otros': '0.00',
            },
        )

        self.assertRedirects(
            response,
            reverse('hoja_costos', kwargs={'pk': self.cotizacion.pk}),
        )
        self.assertEqual(self.cotizacion.detalles.count(), 2)

    def test_existing_catalog_item_can_be_added_as_a_cost(self):
        response = self.client.post(
            reverse('agregar_detalle', kwargs={'pk': self.cotizacion.pk}),
            {
                'item': str(self.item.pk),
                'cantidad': '1',
                'unidad': 'u.',
                'preventa_responsable': '',
                'linea_negocio': '',
                'marca': '',
                'tipo_proyecto': '',
                'mano_obra': '0.00',
                'movilizacion': '0.00',
                'materiales_instalacion': '0.00',
                'otros': '0.00',
            },
        )

        self.assertRedirects(
            response,
            reverse('detalle_cotizacion', kwargs={'pk': self.cotizacion.pk}),
        )
        self.assertEqual(self.cotizacion.detalles.count(), 2)
        self.assertEqual(self.cotizacion.detalles.order_by('-pk').first().item, self.item)

    def test_new_catalog_item_is_created_and_added_to_cost_sheet(self):
        response = self.client.post(
            reverse('agregar_detalle', kwargs={'pk': self.cotizacion.pk}),
            {
                'item': '',
                'crear_item': 'on',
                'cantidad': '2',
                'unidad': 'u.',
                'preventa_responsable': '',
                'linea_negocio': '',
                'marca': '',
                'tipo_proyecto': '',
                'mano_obra': '5.00',
                'movilizacion': '0.00',
                'materiales_instalacion': '0.00',
                'otros': '0.00',
                'nuevo-nombre': 'Nuevo equipo',
                'nuevo-descripcion': 'Equipo para prueba',
                'nuevo-modelo': 'NE-01',
                'nuevo-unidad': 'u.',
                'nuevo-marca': 'Marca nueva',
                'nuevo-costo': '50.00',
                'nuevo-proveedor': str(self.proveedor.pk),
                'nuevo-categoria': '',
            },
        )

        self.assertRedirects(
            response,
            reverse('detalle_cotizacion', kwargs={'pk': self.cotizacion.pk}),
        )
        nuevo_item = Item.objects.get(nombre='Nuevo equipo')
        detalle = self.cotizacion.detalles.order_by('-pk').first()
        self.assertEqual(detalle.item, nuevo_item)
        self.assertEqual(detalle.precio_lista, Decimal('50.00'))
        self.assertEqual(nuevo_item.modelo, 'NE-01')
        self.assertEqual(self.cotizacion.detalles.count(), 2)

    def test_closed_quotes_keep_full_item_crud_and_reopen_when_changed(self):
        detalle = self.cotizacion.detalles.first()
        self.cotizacion.estado = Cotizacion.Estado.ADJUDICADA
        self.cotizacion.adjudicado_a = 'Cliente'
        self.cotizacion.save(update_fields=['estado', 'adjudicado_a'])

        sheet_response = self.client.get(
            reverse('hoja_costos', kwargs={'pk': self.cotizacion.pk}),
        )
        self.assertContains(sheet_response, 'Ingresar nuevo costo')
        self.assertContains(
            sheet_response,
            reverse('editar_detalle', kwargs={'detalle_pk': detalle.pk}),
        )
        self.assertContains(
            sheet_response,
            reverse('eliminar_detalle', kwargs={'detalle_pk': detalle.pk}),
        )

        edit_response = self.client.post(
            reverse('editar_detalle', kwargs={'detalle_pk': detalle.pk}),
            {
                'item': str(self.item.pk),
                'cantidad': '3',
                'unidad': 'u.',
                'preventa_responsable': '',
                'linea_negocio': '',
                'marca': '',
                'tipo_proyecto': '',
                'mano_obra': '5.00',
                'movilizacion': '0.00',
                'materiales_instalacion': '2.00',
                'otros': '0.00',
            },
        )
        self.assertRedirects(
            edit_response,
            reverse('detalle_cotizacion', kwargs={'pk': self.cotizacion.pk}),
        )
        self.cotizacion.refresh_from_db()
        detalle.refresh_from_db()
        self.assertEqual(detalle.cantidad, 3)
        self.assertEqual(self.cotizacion.estado, Cotizacion.Estado.PENDIENTE)
        self.assertEqual(self.cotizacion.adjudicado_a, '')

        self.cotizacion.estado = Cotizacion.Estado.RECHAZADA
        self.cotizacion.save(update_fields=['estado'])
        delete_response = self.client.post(
            reverse('eliminar_detalle', kwargs={'detalle_pk': detalle.pk}),
        )
        self.assertRedirects(
            delete_response,
            reverse('detalle_cotizacion', kwargs={'pk': self.cotizacion.pk}),
        )
        self.cotizacion.refresh_from_db()
        self.assertFalse(DetalleCotizacion.objects.filter(pk=detalle.pk).exists())
        self.assertEqual(self.cotizacion.estado, Cotizacion.Estado.PENDIENTE)

    def test_invalid_new_catalog_item_is_not_saved(self):
        response = self.client.post(
            reverse('agregar_detalle', kwargs={'pk': self.cotizacion.pk}),
            {
                'item': '',
                'crear_item': 'on',
                'cantidad': '1',
                'unidad': '',
                'preventa_responsable': '',
                'linea_negocio': '',
                'marca': '',
                'tipo_proyecto': '',
                'mano_obra': '0.00',
                'movilizacion': '0.00',
                'materiales_instalacion': '0.00',
                'otros': '0.00',
                'nuevo-nombre': 'Costo incompleto',
                'nuevo-descripcion': '',
                'nuevo-modelo': '',
                'nuevo-unidad': 'u.',
                'nuevo-marca': '',
                'nuevo-costo': '',
                'nuevo-proveedor': str(self.proveedor.pk),
                'nuevo-categoria': '',
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['nuevo_item_form'].has_error('costo'))
        self.assertFalse(Item.objects.filter(nombre='Costo incompleto').exists())
        self.assertEqual(self.cotizacion.detalles.count(), 1)

    def test_dashboard_renders_with_cost_fields(self):
        response = self.client.get(reverse('dashboard'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Dashboard comercial')
        self.assertContains(response, 'Ver todas')

    def test_commercial_registration_screen_is_removed_but_costs_remain(self):
        self.assertEqual(self.client.get('/cotizaciones/').status_code, 404)
        self.assertEqual(self.client.get('/cotizaciones/crear/').status_code, 404)
        self.assertEqual(
            self.client.get(reverse('lista_costos')).status_code,
            200,
        )

    def test_saving_import_costs_does_not_change_quote_sales_total(self):
        subtotal_original = self.cotizacion.subtotal

        response = self.client.post(
            reverse('hoja_costos', kwargs={'pk': self.cotizacion.pk}),
            {
                'costo_importacion': '25.00',
                'costo_nacionalizacion': '15.00',
            },
        )

        self.assertRedirects(
            response,
            reverse('hoja_costos', kwargs={'pk': self.cotizacion.pk}),
        )
        self.cotizacion.refresh_from_db()
        self.assertEqual(self.cotizacion.costo_importacion, Decimal('25.00'))
        self.assertEqual(self.cotizacion.costo_nacionalizacion, Decimal('15.00'))
        self.assertEqual(self.cotizacion.subtotal, subtotal_original)

    def test_negative_import_cost_is_rejected(self):
        response = self.client.post(
            reverse('hoja_costos', kwargs={'pk': self.cotizacion.pk}),
            {
                'costo_importacion': '-1.00',
                'costo_nacionalizacion': '0.00',
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['form'].has_error('costo_importacion'))
        self.cotizacion.refresh_from_db()
        self.assertEqual(self.cotizacion.costo_importacion, Decimal('0.00'))
