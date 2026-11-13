from django import forms
from django.db.models.functions import Lower, Trim

from .models import Categoria, Cuadrilla, Item, OpcionLista, Proveedor


class DuplicateAwareModelForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.has_duplicate_error = False

    def add_duplicate_error(self, field_name, message):
        self.has_duplicate_error = True
        self.add_error(field_name, message)


class ProveedorForm(DuplicateAwareModelForm):
    def clean_nombre(self):
        nombre = self.cleaned_data['nombre']
        normalized = nombre.strip().lower()
        duplicates = Proveedor.objects.annotate(
            nombre_normalizado=Lower(Trim('nombre')),
        ).filter(nombre_normalizado=normalized)
        if self.instance.pk:
            duplicates = duplicates.exclude(pk=self.instance.pk)
        if duplicates.exists():
            self.add_duplicate_error(
                'nombre',
                'Este proveedor ya está registrado. Verifica el nombre antes de guardar.',
            )
        return nombre

    class Meta:
        model = Proveedor
        fields = [
            'nombre',
            'contacto',
            'email',
            'telefono',
            'ciudad',
            'direccion',
            'credito',
            'observaciones',
        ]
        widgets = {
            'nombre': forms.TextInput(attrs={'class': 'form-control'}),
            'contacto': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'telefono': forms.TextInput(attrs={'class': 'form-control'}),
            'ciudad': forms.TextInput(attrs={'class': 'form-control'}),
            'direccion': forms.TextInput(attrs={'class': 'form-control'}),
            'credito': forms.TextInput(attrs={'class': 'form-control'}),
            'observaciones': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }


class CategoriaForm(DuplicateAwareModelForm):
    def clean_nombre(self):
        nombre = self.cleaned_data['nombre']
        normalized = nombre.strip().lower()
        duplicates = Categoria.objects.annotate(
            nombre_normalizado=Lower(Trim('nombre')),
        ).filter(nombre_normalizado=normalized)
        if self.instance.pk:
            duplicates = duplicates.exclude(pk=self.instance.pk)
        if duplicates.exists():
            self.add_duplicate_error(
                'nombre',
                'Esta categoría ya está registrada. Verifica el nombre antes de guardar.',
            )
        return nombre

    class Meta:
        model = Categoria
        fields = ['nombre']
        widgets = {
            'nombre': forms.TextInput(attrs={'class': 'form-control'}),
        }


class ItemForm(DuplicateAwareModelForm):
    def clean(self):
        cleaned_data = super().clean()
        nombre = cleaned_data.get('nombre')
        marca = cleaned_data.get('marca')
        modelo = cleaned_data.get('modelo')
        proveedor = cleaned_data.get('proveedor')
        if nombre is None or marca is None or modelo is None or proveedor is None:
            return cleaned_data

        duplicates = Item.objects.annotate(
            nombre_normalizado=Lower(Trim('nombre')),
            marca_normalizada=Lower(Trim('marca')),
            modelo_normalizado=Lower(Trim('modelo')),
        ).filter(
            nombre_normalizado=nombre.strip().lower(),
            marca_normalizada=marca.strip().lower(),
            modelo_normalizado=modelo.strip().lower(),
            proveedor=proveedor,
        )
        if self.instance.pk:
            duplicates = duplicates.exclude(pk=self.instance.pk)
        if duplicates.exists():
            self.add_duplicate_error(
                'nombre',
                'Ya existe un ítem con el mismo nombre, marca, modelo y proveedor.',
            )
        return cleaned_data

    class Meta:
        model = Item
        fields = [
            'nombre',
            'descripcion',
            'modelo',
            'unidad',
            'marca',
            'costo',
            'proveedor',
            'categoria',
        ]
        widgets = {
            'nombre': forms.TextInput(attrs={'class': 'form-control'}),
            'descripcion': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'modelo': forms.TextInput(attrs={'class': 'form-control'}),
            'unidad': forms.TextInput(attrs={'class': 'form-control'}),
            'marca': forms.TextInput(attrs={'class': 'form-control'}),
            'costo': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'proveedor': forms.Select(attrs={'class': 'form-select'}),
            'categoria': forms.Select(attrs={'class': 'form-select'}),
        }


class CuadrillaForm(DuplicateAwareModelForm):
    def clean_nombre(self):
        nombre = self.cleaned_data['nombre']
        normalized = nombre.strip().lower()
        duplicates = Cuadrilla.objects.annotate(
            nombre_normalizado=Lower(Trim('nombre')),
        ).filter(nombre_normalizado=normalized)
        if self.instance.pk:
            duplicates = duplicates.exclude(pk=self.instance.pk)
        if duplicates.exists():
            self.add_duplicate_error(
                'nombre',
                'Esta instalación / cuadrilla ya está registrada con ese nombre.',
            )
        return nombre

    class Meta:
        model = Cuadrilla
        fields = [
            'nombre',
            'especialidad',
            'factura',
            'telefono',
            'ciudad',
            'direccion',
            'observaciones',
        ]
        widgets = {
            'nombre': forms.TextInput(attrs={'class': 'form-control'}),
            'especialidad': forms.TextInput(attrs={'class': 'form-control'}),
            'factura': forms.TextInput(attrs={'class': 'form-control'}),
            'telefono': forms.TextInput(attrs={'class': 'form-control'}),
            'ciudad': forms.TextInput(attrs={'class': 'form-control'}),
            'direccion': forms.TextInput(attrs={'class': 'form-control'}),
            'observaciones': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }


class OpcionListaForm(DuplicateAwareModelForm):
    def clean(self):
        cleaned_data = super().clean()
        tipo = cleaned_data.get('tipo')
        valor = cleaned_data.get('valor')
        if tipo is None or valor is None:
            return cleaned_data

        duplicates = OpcionLista.objects.filter(tipo=tipo, valor=valor)
        if self.instance.pk:
            duplicates = duplicates.exclude(pk=self.instance.pk)
        if duplicates.exists():
            self.add_duplicate_error(
                'valor',
                'Ya existe una opción con este tipo y valor.',
            )
        return cleaned_data

    class Meta:
        model = OpcionLista
        fields = ['tipo', 'valor', 'activo']
        widgets = {
            'tipo': forms.Select(attrs={'class': 'form-select'}),
            'valor': forms.TextInput(attrs={'class': 'form-control'}),
            'activo': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
