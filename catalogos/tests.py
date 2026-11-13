from django.test import TestCase
from django.template.loader import render_to_string

from .forms import CategoriaForm, CuadrillaForm, ItemForm, OpcionListaForm, ProveedorForm
from .models import Categoria, Cuadrilla, Item, OpcionLista, Proveedor


class DuplicateCatalogFormTests(TestCase):
    def test_supplier_duplicate_uses_normalized_name(self):
        Proveedor.objects.create(nombre='Proveedor Uno')

        form = ProveedorForm(data={'nombre': ' proveedor uno '})

        self.assertFalse(form.is_valid())
        self.assertTrue(form.has_duplicate_error)
        self.assertIn('ya está registrado', form.errors['nombre'][0])
        self.assertIn(
            'Registro duplicado',
            render_to_string('partials/form_duplicate_error.html', {'form': form}),
        )

    def test_category_duplicate_uses_normalized_name(self):
        Categoria.objects.create(nombre='Seguridad')

        form = CategoriaForm(data={'nombre': ' seguridad '})

        self.assertFalse(form.is_valid())
        self.assertTrue(form.has_duplicate_error)
        self.assertIn('ya está registrada', form.errors['nombre'][0])

    def test_item_duplicate_matches_normalized_fields_and_supplier(self):
        proveedor = Proveedor.objects.create(nombre='Proveedor Uno')
        Item.objects.create(
            nombre='Cámara',
            marca='Marca X',
            modelo='Modelo 1',
            unidad='u.',
            costo='10.00',
            proveedor=proveedor,
        )

        form = ItemForm(data={
            'nombre': ' cámara ',
            'marca': ' marca x ',
            'modelo': ' modelo 1 ',
            'unidad': 'u.',
            'costo': '12.00',
            'proveedor': proveedor.pk,
            'categoria': '',
        })

        self.assertFalse(form.is_valid())
        self.assertTrue(form.has_duplicate_error)
        self.assertIn('mismo nombre, marca, modelo y proveedor', form.errors['nombre'][0])

    def test_crew_duplicate_uses_normalized_name(self):
        Cuadrilla.objects.create(nombre='Equipo Instalación')

        form = CuadrillaForm(data={'nombre': ' equipo instalación '})

        self.assertFalse(form.is_valid())
        self.assertTrue(form.has_duplicate_error)
        self.assertIn('ya está registrada', form.errors['nombre'][0])

    def test_list_option_duplicate_matches_type_and_value(self):
        OpcionLista.objects.create(tipo=OpcionLista.Tipo.MARCA, valor='Marca X')

        form = OpcionListaForm(data={
            'tipo': OpcionLista.Tipo.MARCA,
            'valor': 'Marca X',
            'activo': 'on',
        })

        self.assertFalse(form.is_valid())
        self.assertTrue(form.has_duplicate_error)
        self.assertIn('tipo y valor', form.errors['valor'][0])
