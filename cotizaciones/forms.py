from decimal import Decimal

from django import forms

from django.core.exceptions import ValidationError as ErrorValidacion

from autenticacion.roles import codigo_rol
from catalogos.forms import CiudadChoiceField, _todas_ciudades, _todas_divisiones
from catalogos.geografia import mapa_geografia
from catalogos.historial import items_vigentes
from catalogos.models import Ciudad, Cuadrilla, Division, Item, Pais
from core.validaciones import validar_ruc, validar_telefono

from .models import CANTIDAD_MAXIMA, Cliente, Cotizacion, DetalleCotizacion, MARGEN_DEFAULT


class EnteroSeparadoresField(forms.IntegerField):
    """Acepta 1.000.000 o 1,000,000 y lo convierte a entero antes de validar el máximo."""

    def to_python(self, value):
        if isinstance(value, str):
            digits = ''.join(c for c in value if c.isdigit())
            if digits:
                value = digits
        return super().to_python(value)


class CotizacionForm(forms.ModelForm):
    cliente_existente = forms.ModelChoiceField(
        queryset=Cliente.objects.filter(estado_cliente=Cliente.EstadoCliente.ACTIVO),
        required=False,
        label='Cliente registrado',
        empty_label='— Nuevo cliente / escribir manualmente —',
        widget=forms.Select(attrs={'class': 'form-select', 'id': 'id_cliente_existente'}),
    )
    cliente_nombre = forms.CharField(
        label='Cliente / Razón social',
        max_length=150,
        widget=forms.TextInput(attrs={'class': 'form-control', 'id': 'id_cliente_nombre'}),
    )
    cliente_ruc = forms.CharField(
        label='RUC / Tax ID',
        max_length=40,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'maxlength': '40',
            'id': 'id_cliente_ruc',
        }),
    )
    cliente_pais = forms.ModelChoiceField(
        label='País',
        required=False,
        queryset=Pais.objects.none(),
        empty_label='—',
        widget=forms.Select(attrs={'class': 'form-select', 'id': 'id_cliente_pais'}),
    )
    cliente_division = forms.ModelChoiceField(
        label='Provincia / Estado',
        required=False,
        queryset=Division.objects.none(),
        empty_label='—',
        widget=forms.Select(attrs={'class': 'form-select', 'id': 'id_cliente_division'}),
    )
    cliente_email = forms.EmailField(
        label='E-mail',
        required=False,
        widget=forms.EmailInput(attrs={'class': 'form-control', 'id': 'id_cliente_email'}),
    )
    cliente_telefono = forms.CharField(
        label='Teléfono',
        max_length=40,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'maxlength': '40',
            'id': 'id_cliente_telefono',
        }),
    )
    cliente_direccion = forms.CharField(
        label='Dirección',
        max_length=255,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'id': 'id_cliente_direccion'}),
    )
    cliente_ciudad = CiudadChoiceField(
        label='Ciudad',
        required=False,
        queryset=Ciudad.objects.none(),
        empty_label='—',
        widget=forms.Select(attrs={'class': 'form-select', 'id': 'id_cliente_ciudad'}),
    )

    class Meta:
        model = Cotizacion
        fields = [
            'descripcion_proceso',
            'numero_contrato',
            'tiempo_entrega',
            'garantia',
            'validez_oferta',
            'nota',
            'observaciones',
        ]
        widgets = {
            'descripcion_proceso': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ej. proceso SERCOP, referencia interna…',
            }),
            'numero_contrato': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Solo sector público',
            }),
            'tiempo_entrega': forms.TextInput(attrs={'class': 'form-control'}),
            'garantia': forms.TextInput(attrs={'class': 'form-control'}),
            'validez_oferta': forms.TextInput(attrs={'class': 'form-control'}),
            'nota': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'observaciones': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }
        labels = {
            'descripcion_proceso': 'Proceso asociado',
            'numero_contrato': 'Número de contrato',
            'tiempo_entrega': 'Tiempo de entrega',
            'garantia': 'Garantía',
            'validez_oferta': 'Validez de la oferta',
            'nota': 'Nota',
            'observaciones': 'Observaciones',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['numero_contrato'].help_text = 'Déjalo vacío si la cotización no es del sector público.'
        self.fields['nota'].help_text = (
            'La cotización no se elimina: el número ya se usó y el correlativo continúa.'
        )
        self.fields['observaciones'].help_text = (
            'Motivo de rechazo, anulación o notas de entrega.'
        )
        self.fields['cliente_ruc'].help_text = (
            'Ecuador: 13 dígitos. Otros países: identificador fiscal de 4 a 40 caracteres.'
        )
        self.fields['cliente_telefono'].help_text = (
            'Ecuador: 10 dígitos. Otros países: formato internacional.'
        )
        self.fields['cliente_pais'].queryset = Pais.objects.order_by('nombre_pais')
        self.fields['cliente_division'].queryset = _todas_divisiones()
        self.fields['cliente_ciudad'].queryset = _todas_ciudades()
        self.geografia_json = mapa_geografia()
        ecuador = Pais.objects.filter(codigo_iso='EC').first()
        cliente = getattr(self.instance, 'cliente', None)
        if self.instance.pk and cliente is not None and not self.is_bound:
            self.fields['cliente_existente'].initial = cliente
            self.fields['cliente_nombre'].initial = cliente.razon_social
            self.fields['cliente_ruc'].initial = cliente.ruc
            self.fields['cliente_email'].initial = cliente.email
            self.fields['cliente_telefono'].initial = cliente.telefono
            self.fields['cliente_direccion'].initial = cliente.direccion
            self.fields['cliente_ciudad'].initial = cliente.ciudad_id
            pais_id = cliente.pais_id
            if not pais_id and cliente.ciudad_id:
                pais_id = cliente.ciudad.division.pais_id
            self.fields['cliente_pais'].initial = pais_id
            if cliente.ciudad_id:
                self.fields['cliente_division'].initial = cliente.ciudad.division_id
        elif not self.is_bound and ecuador:
            self.fields['cliente_pais'].initial = ecuador.pk
        self.fields['cliente_telefono'].widget.attrs['maxlength'] = '40'

    def clean_cliente_ruc(self):
        return (self.cleaned_data.get('cliente_ruc') or '').strip()

    def clean_cliente_telefono(self):
        return (self.cleaned_data.get('cliente_telefono') or '').strip()

    def clean(self):
        cleaned = super().clean()
        pais = cleaned.get('cliente_pais')
        division = cleaned.get('cliente_division')
        ciudad = cleaned.get('cliente_ciudad')
        if division and pais and division.pais_id != pais.pk:
            self.add_error('cliente_division', 'La provincia o el estado no pertenece a ese país.')
        if ciudad and division and ciudad.division_id != division.pk:
            self.add_error('cliente_ciudad', 'La ciudad no pertenece a esa provincia o estado.')
        if ciudad and pais and ciudad.division.pais_id != pais.pk:
            self.add_error('cliente_ciudad', 'La ciudad no pertenece a ese país.')
        elif ciudad and not pais:
            cleaned['cliente_pais'] = ciudad.division.pais
            pais = cleaned['cliente_pais']
        try:
            cleaned['cliente_ruc'] = validar_ruc(cleaned.get('cliente_ruc'), pais=pais)
        except ErrorValidacion as exc:
            self.add_error('cliente_ruc', exc)
        try:
            validar_telefono(cleaned.get('cliente_telefono') or '', pais=pais)
        except ErrorValidacion as exc:
            self.add_error('cliente_telefono', exc)
        ruc = (cleaned.get('cliente_ruc') or '').strip()
        if ruc:
            qs = Cliente.objects.filter(ruc__iexact=ruc)
            existente = cleaned.get('cliente_existente')
            if existente:
                qs = qs.exclude(pk=existente.pk)
            elif self.instance.pk and getattr(self.instance, 'cliente_id', None):
                qs = qs.exclude(pk=self.instance.cliente_id)
            if qs.exists():
                self.add_error('cliente_ruc', 'Ya existe un cliente con ese RUC / Tax ID.')
        return cleaned

    def save(self, commit=True):
        instance = super().save(commit=False)
        datos = self.cleaned_data
        cliente = datos.get('cliente_existente')

        if not cliente and datos.get('cliente_ruc'):
            cliente = Cliente.objects.filter(ruc=datos['cliente_ruc']).first()
        if not cliente and datos.get('cliente_nombre'):
            cliente = Cliente.objects.filter(
                razon_social__iexact=datos['cliente_nombre'],
                estado_cliente=Cliente.EstadoCliente.ACTIVO,
            ).first()

        campos = dict(
            razon_social=datos['cliente_nombre'],
            ruc=datos['cliente_ruc'],
            direccion=datos.get('cliente_direccion') or '',
            pais=datos.get('cliente_pais'),
            ciudad=datos.get('cliente_ciudad'),
            telefono=datos.get('cliente_telefono') or '',
            email=datos.get('cliente_email') or '',
            estado_cliente=Cliente.EstadoCliente.ACTIVO,
        )
        if cliente:
            for campo, valor in campos.items():
                setattr(cliente, campo, valor)
        else:
            cliente = Cliente(**campos)
        if commit:
            cliente.save()
            instance.cliente = cliente
            instance.save()
        else:
            instance.cliente = cliente
        return instance


class DetalleCotizacionForm(forms.ModelForm):
    cantidad = EnteroSeparadoresField(
        label='Cantidad',
        min_value=1,
        max_value=CANTIDAD_MAXIMA,
        error_messages={'max_value': 'La cantidad máxima por ítem es 1.000.'},
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'min': '1',
            'max': str(CANTIDAD_MAXIMA),
            'step': '1',
        }),
    )
    margen_porcentaje = forms.DecimalField(
        label='Margen (%)',
        min_value=0,
        decimal_places=2,
        initial=(MARGEN_DEFAULT * 100),
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'step': '0.01',
            'min': '0',
        }),
    )

    class Meta:
        model = DetalleCotizacion
        fields = [
            'item',
            'cantidad',
            'cuadrilla',
            'mano_obra',
            'movilizacion',
            'materiales_instalacion',
            'otros',
        ]
        widgets = {
            'item': forms.Select(attrs={'class': 'form-select', 'id': 'id_detalle_item'}),
            'cantidad': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '1',
                'max': str(CANTIDAD_MAXIMA),
                'step': '1',
            }),
            'cuadrilla': forms.Select(attrs={'class': 'form-select'}),
            'mano_obra': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0'}),
            'movilizacion': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0'}),
            'materiales_instalacion': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0'}),
            'otros': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0'}),
        }
        labels = {
            'item': 'Ítem / Descripción',
            'cantidad': 'Cantidad',
            'cuadrilla': 'Cuadrilla (opcional)',
            'mano_obra': 'Mano de obra',
            'movilizacion': 'Movilización',
            'materiales_instalacion': 'Materiales de instalación',
            'otros': 'Otros costos',
        }
        help_texts = {
            'item': 'Marca, modelo, unidad y proveedor se leen del catálogo (no se copian en la línea).',
            'cantidad': 'Máximo 1.000 unidades por ítem.',
            'cuadrilla': 'Si aplica, la cuadrilla que ejecutará esta línea.',
        }

    def __init__(self, *args, user=None, cotizacion=None, **kwargs):
        self.user = user
        self.cotizacion = cotizacion
        super().__init__(*args, **kwargs)
        ids = set(items_vigentes().values_list('pk', flat=True))
        if self.instance.pk and self.instance.item_id:
            ids.add(self.instance.item_id)
        self.fields['item'].queryset = (
            Item.objects.filter(pk__in=ids)
            .select_related('proveedor', 'categoria', 'modelo__marca', 'unidad')
            .order_by('nombre_item')
        )
        self.fields['item'].label_from_instance = lambda obj: (
            f'{obj.nombre_item} — stock {obj.stock_item}'
            + (f' — {obj.modelo_item}' if obj.modelo_item else '')
        )
        self.fields['cuadrilla'].queryset = Cuadrilla.objects.order_by('nombre')
        self.fields['cuadrilla'].required = False
        self.fields['cuadrilla'].empty_label = '—'

        es_admin = bool(
            user and (getattr(user, 'is_superuser', False) or codigo_rol(user) == 'ADMINISTRADOR')
        )
        if not es_admin:
            self.fields['margen_porcentaje'].initial = MARGEN_DEFAULT * 100
            self.fields['margen_porcentaje'].disabled = True
            self.fields['margen_porcentaje'].help_text = 'Solo el administrador puede variar el margen (62%).'

        if self.instance and self.instance.pk:
            self.fields['margen_porcentaje'].initial = self.instance.margen_porcentaje
        self.fields['cantidad'].widget.attrs['max'] = str(CANTIDAD_MAXIMA)

    def clean_cantidad(self):
        cantidad = self.cleaned_data.get('cantidad')
        if cantidad is None:
            return cantidad
        if cantidad > CANTIDAD_MAXIMA:
            raise forms.ValidationError('La cantidad máxima por ítem es 1.000.')
        return cantidad

    def clean(self):
        cleaned = super().clean()
        es_admin = bool(
            self.user
            and (getattr(self.user, 'is_superuser', False) or codigo_rol(self.user) == 'ADMINISTRADOR')
        )
        if es_admin:
            pct = cleaned.get('margen_porcentaje')
            if pct is None:
                pct = MARGEN_DEFAULT * 100
            cleaned['margen'] = (Decimal(pct) / Decimal('100')).quantize(Decimal('0.01'))
        else:
            cleaned['margen'] = MARGEN_DEFAULT
            cleaned['margen_porcentaje'] = MARGEN_DEFAULT * 100

        return cleaned

    def save(self, commit=True):
        instance = super().save(commit=False)
        instance.margen = self.cleaned_data.get('margen', MARGEN_DEFAULT)
        if commit:
            instance.save()
        return instance


class AdjudicarCotizacionForm(forms.Form):
    adjudicado_a = forms.CharField(
        label='Adjudicada a',
        max_length=150,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Nombre de la persona / ejecutivo',
        }),
        help_text='Indica a quién se adjudica la venta cuando el cliente acepta.',
    )
