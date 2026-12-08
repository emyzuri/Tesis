from django import forms
from django.core.exceptions import ValidationError
from django.utils.safestring import mark_safe

from core.validaciones import (
    es_ecuador,
    existe_nombre,
    normalizar_nombre,
    validar_identificacion_fiscal,
    validar_telefono,
)

from .geografia import mapa_geografia
from .models import Categoria, Ciudad, Cuadrilla, Division, Item, Pais, Proveedor
from .normalizacion import asegurar_modelo, asegurar_unidad


class EstrellasInput(forms.RadioSelect):
    def id_for_label(self, id_):
        return f'{id_}_1' if id_ else id_

    def render(self, name, value, attrs=None, renderer=None):
        valor_actual = '' if value is None else str(value)
        if valor_actual not in {'1', '2', '3'}:
            valor_actual = '2'
        id_base = (attrs or {}).get('id', f'id_{name}')
        partes = [
            f'<div class="star-picker">'
            f'<input type="hidden" name="{name}" value="2">'
        ]
        for valor, _etiqueta in reversed(list(self.choices)):
            valor = str(valor)
            if valor not in {'1', '2', '3'}:
                continue
            input_id = f'{id_base}_{valor}'
            marcado = ' checked' if valor == valor_actual else ''
            partes.append(
                f'<input type="radio" class="star-picker-input" name="{name}" '
                f'value="{valor}" id="{input_id}"{marcado}>'
                f'<label class="star-picker-label" for="{input_id}" '
                f'aria-label="{valor} de 3 estrellas">'
                f'<i class="bi bi-star-fill"></i></label>'
            )
        partes.append('</div>')
        return mark_safe(''.join(partes))


class CiudadChoiceIterator(forms.models.ModelChoiceIterator):
    def __iter__(self):
        if self.field.empty_label is not None:
            yield ('', self.field.empty_label)
        agrupado = {}
        for obj in self.queryset:
            grupo = obj.division.nombre_division if obj.division_id else 'Otras'
            agrupado.setdefault(grupo, []).append(self.choice(obj))
        for grupo in sorted(agrupado):
            yield (grupo, agrupado[grupo])


class CiudadChoiceField(forms.ModelChoiceField):
    iterator = CiudadChoiceIterator


def _ciudades_ecuador():
    return Ciudad.objects.select_related('division', 'division__pais').filter(
        division__pais__codigo_iso='EC',
    ).order_by('division__nombre_division', 'nombre_ciudad')


def _provincias_ecuador():
    return Division.objects.filter(
        pais__codigo_iso='EC',
        tipo_division=Division.Tipo.PROVINCIA,
    ).order_by('nombre_division')


def _todas_ciudades():
    return Ciudad.objects.select_related('division', 'division__pais').order_by(
        'division__pais__nombre_pais',
        'division__nombre_division',
        'nombre_ciudad',
    )


def _todas_divisiones():
    return Division.objects.select_related('pais').order_by(
        'pais__nombre_pais',
        'nombre_division',
    )


class ProveedorForm(forms.ModelForm):
    class Meta:
        model = Proveedor
        fields = [
            'nombre_proveedor',
            'contacto_proveedor',
            'email_proveedor',
            'identificacion_fiscal',
            'telefono_proveedor',
            'pais',
            'division',
            'ciudad',
            'direccion_proveedor',
            'calificacion',
            'observaciones_proveedor',
        ]
        widgets = {
            'nombre_proveedor': forms.TextInput(attrs={'class': 'form-control'}),
            'contacto_proveedor': forms.TextInput(attrs={'class': 'form-control'}),
            'email_proveedor': forms.EmailInput(attrs={'class': 'form-control'}),
            'identificacion_fiscal': forms.TextInput(attrs={
                'class': 'form-control',
                'id': 'id_identificacion_fiscal',
                'maxlength': '40',
            }),
            'telefono_proveedor': forms.TextInput(attrs={
                'class': 'form-control',
                'id': 'id_telefono_proveedor',
                'maxlength': '40',
            }),
            'pais': forms.Select(attrs={'class': 'form-select', 'id': 'id_pais'}),
            'division': forms.Select(attrs={'class': 'form-select', 'id': 'id_division'}),
            'ciudad': forms.Select(attrs={'class': 'form-select', 'id': 'id_ciudad'}),
            'direccion_proveedor': forms.TextInput(attrs={'class': 'form-control'}),
            'calificacion': EstrellasInput(),
            'observaciones_proveedor': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }
        labels = {
            'nombre_proveedor': 'Nombre',
            'contacto_proveedor': 'Contacto',
            'email_proveedor': 'E-mail',
            'identificacion_fiscal': 'RUC / Tax ID',
            'telefono_proveedor': 'Teléfono',
            'pais': 'País',
            'division': 'Provincia / Estado',
            'ciudad': 'Ciudad',
            'direccion_proveedor': 'Dirección',
            'calificacion': 'Calificación',
            'observaciones_proveedor': 'Observaciones',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['pais'].queryset = Pais.objects.order_by('nombre_pais')
        self.fields['pais'].empty_label = '—'
        self.fields['division'].queryset = _todas_divisiones()
        self.fields['division'].empty_label = '—'
        self.fields['ciudad'].queryset = _todas_ciudades()
        self.fields['ciudad'].empty_label = '—'
        self.fields['identificacion_fiscal'].help_text = (
            'En Ecuador: 13 dígitos. En otros países: EIN u otro identificador (4 a 40 caracteres).'
        )
        self.fields['telefono_proveedor'].help_text = (
            'En Ecuador: 10 dígitos. En otros países: formato internacional.'
        )
        self.fields['calificacion'].required = True
        self.fields['calificacion'].choices = Proveedor.Calificacion.choices
        self.fields['calificacion'].help_text = (
            'De 1 a 3 estrellas, según el criterio acordado. El valor se guarda en la base.'
        )
        if not self.is_bound:
            self.initial.setdefault('calificacion', Proveedor.Calificacion.MEDIA)
            if not self.instance.pk:
                ecuador = Pais.objects.filter(codigo_iso='EC').first()
                if ecuador:
                    self.initial.setdefault('pais', ecuador.pk)
        self.geografia_json = mapa_geografia()

    def clean_nombre_proveedor(self):
        nombre = (self.cleaned_data.get('nombre_proveedor') or '').strip()
        if existe_nombre(Proveedor, nombre, pk=self.instance.pk, campo='nombre_proveedor'):
            raise forms.ValidationError('Ya existe un proveedor con ese nombre.')
        return nombre

    def clean_telefono_proveedor(self):
        return (self.cleaned_data.get('telefono_proveedor') or '').strip()

    def clean_calificacion(self):
        valor = self.cleaned_data.get('calificacion')
        try:
            valor = int(valor)
        except (TypeError, ValueError):
            raise forms.ValidationError('Elige una calificación de 1 a 3 estrellas.')
        if valor not in {1, 2, 3}:
            raise forms.ValidationError('Elige una calificación de 1 a 3 estrellas.')
        return valor

    def clean(self):
        cleaned = super().clean()
        pais = cleaned.get('pais')
        division = cleaned.get('division')
        ciudad = cleaned.get('ciudad')
        if division and pais and division.pais_id != pais.pk:
            self.add_error('division', 'La provincia o el estado no pertenece a ese país.')
        if ciudad and division and ciudad.division_id != division.pk:
            self.add_error('ciudad', 'La ciudad no pertenece a esa provincia o estado.')
        elif ciudad and not division:
            cleaned['division'] = ciudad.division
            if not pais:
                cleaned['pais'] = ciudad.division.pais
        if ciudad and pais and ciudad.division.pais_id != pais.pk:
            self.add_error('ciudad', 'La ciudad no pertenece a ese país.')
        try:
            cleaned['identificacion_fiscal'] = validar_identificacion_fiscal(
                cleaned.get('identificacion_fiscal'),
                pais,
                obligatorio=es_ecuador(pais),
            )
        except ValidationError as exc:
            self.add_error('identificacion_fiscal', exc)
        try:
            validar_telefono(cleaned.get('telefono_proveedor') or '', pais=pais)
        except ValidationError as exc:
            self.add_error('telefono_proveedor', exc)
        identificacion = (cleaned.get('identificacion_fiscal') or '').strip()
        if identificacion:
            qs = Proveedor.objects.filter(identificacion_fiscal__iexact=identificacion)
            if self.instance.pk:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                self.add_error('identificacion_fiscal', 'Ya existe un proveedor con esa identificación fiscal.')
        return cleaned


class CategoriaForm(forms.ModelForm):
    class Meta:
        model = Categoria
        fields = ['nombre']
        widgets = {
            'nombre': forms.TextInput(attrs={'class': 'form-control'}),
        }

    def clean_nombre(self):
        nombre = (self.cleaned_data.get('nombre') or '').strip()
        if existe_nombre(Categoria, nombre, pk=self.instance.pk):
            raise forms.ValidationError('Ya existe una categoría con ese nombre.')
        return nombre


class ItemForm(forms.ModelForm):
    marca_texto = forms.CharField(
        label='Marca',
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control'}),
        help_text='Se guarda una sola vez en el catálogo de marcas.',
    )
    modelo_texto = forms.CharField(
        label='Modelo',
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control'}),
        help_text='El modelo pertenece a la marca (no se duplica por ítem).',
    )
    unidad_texto = forms.CharField(
        label='Unidad',
        max_length=20,
        initial='u.',
        widget=forms.TextInput(attrs={'class': 'form-control'}),
        help_text='Unidad de medida del catálogo (ej. u., m.).',
    )

    class Meta:
        model = Item
        fields = [
            'nombre_item',
            'descripcion_item',
            'costo_item',
            'stock_item',
            'observaciones_item',
            'proveedor',
            'categoria',
        ]
        widgets = {
            'nombre_item': forms.TextInput(attrs={'class': 'form-control'}),
            'descripcion_item': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'costo_item': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0'}),
            'stock_item': forms.NumberInput(attrs={'class': 'form-control', 'step': '1', 'min': '0'}),
            'observaciones_item': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'proveedor': forms.Select(attrs={'class': 'form-select'}),
            'categoria': forms.Select(attrs={'class': 'form-select'}),
        }
        labels = {
            'nombre_item': 'Nombre',
            'descripcion_item': 'Descripción',
            'costo_item': 'Costo',
            'stock_item': 'Stock en bodega',
            'observaciones_item': 'Observaciones',
        }
        help_texts = {
            'stock_item': 'Unidades en bodega. Si la cotización pide más, se guarda y avisa el faltante.',
            'observaciones_item': 'Motivo de baja u otros cambios del ítem.',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from catalogos.historial import activos
        ids = set(activos(Proveedor).values_list('pk', flat=True))
        if self.instance.pk and self.instance.proveedor_id:
            ids.add(self.instance.proveedor_id)
        self.fields['proveedor'].queryset = Proveedor.objects.filter(
            pk__in=ids,
        ).order_by('nombre_proveedor')
        if self.instance.pk:
            self.fields['marca_texto'].initial = self.instance.marca_item
            self.fields['modelo_texto'].initial = self.instance.modelo_item
            self.fields['unidad_texto'].initial = self.instance.unidad_item or 'u.'
        self.order_fields([
            'nombre_item',
            'descripcion_item',
            'marca_texto',
            'modelo_texto',
            'unidad_texto',
            'costo_item',
            'stock_item',
            'proveedor',
            'categoria',
            'observaciones_item',
        ])

    def clean(self):
        cleaned = super().clean()
        nombre = (cleaned.get('nombre_item') or '').strip()
        proveedor = cleaned.get('proveedor')
        cleaned['nombre_item'] = nombre
        if not nombre or proveedor is None:
            return cleaned
        qs = Item.objects.filter(proveedor=proveedor)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        clave = normalizar_nombre(nombre)
        for actual in qs.values_list('nombre_item', flat=True):
            if normalizar_nombre(actual) == clave:
                self.add_error('nombre_item', 'Ese proveedor ya tiene un ítem con ese nombre.')
                break
        return cleaned

    def save(self, commit=True):
        instance = super().save(commit=False)
        instance.unidad = asegurar_unidad(self.cleaned_data.get('unidad_texto'))
        instance.modelo = asegurar_modelo(
            self.cleaned_data.get('marca_texto'),
            self.cleaned_data.get('modelo_texto'),
        )
        if commit:
            instance.save()
        return instance


class CuadrillaForm(forms.ModelForm):
    ciudad = CiudadChoiceField(
        queryset=Ciudad.objects.none(),
        required=False,
        empty_label='—',
        widget=forms.Select(attrs={'class': 'form-select'}),
        label='Ciudad',
    )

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
            'telefono': forms.TextInput(attrs={
                'class': 'form-control',
                'inputmode': 'numeric',
                'maxlength': '10',
                'placeholder': '10 dígitos',
                'pattern': r'\d{10}',
            }),
            'direccion': forms.TextInput(attrs={'class': 'form-control'}),
            'observaciones': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['ciudad'].queryset = _ciudades_ecuador()

    def clean_nombre(self):
        nombre = (self.cleaned_data.get('nombre') or '').strip()
        if existe_nombre(Cuadrilla, nombre, pk=self.instance.pk):
            raise forms.ValidationError('Ya existe una cuadrilla con ese nombre.')
        return nombre

    def clean_telefono(self):
        telefono = (self.cleaned_data.get('telefono') or '').strip()
        validar_telefono(telefono)
        return telefono
