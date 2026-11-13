from decimal import Decimal

from django import forms

from catalogos.models import Item, OpcionLista

from .models import Cliente, Cotizacion, DetalleCotizacion, MARGEN_DEFAULT
from .utils import huella_ruc


class ClienteSeguroForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name in ('razon_social', 'ruc', 'telefono'):
            self.fields[field_name].required = True

    class Meta:
        model = Cliente
        fields = [
            'razon_social',
            'ruc',
            'telefono',
            'direccion',
            'ciudad',
            'email',
            'contacto',
            'cargo',
        ]
        widgets = {
            'razon_social': forms.TextInput(attrs={'class': 'form-control'}),
            'ruc': forms.TextInput(attrs={'class': 'form-control'}),
            'telefono': forms.TextInput(attrs={'class': 'form-control'}),
            'direccion': forms.TextInput(attrs={'class': 'form-control'}),
            'ciudad': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'contacto': forms.TextInput(attrs={'class': 'form-control'}),
            'cargo': forms.TextInput(attrs={'class': 'form-control'}),
        }


def _opciones(tipo):
    return [('', '— Seleccionar —')] + [
        (o.valor, o.valor)
        for o in OpcionLista.objects.filter(tipo=tipo, activo=True).order_by('valor')
    ]


def _aplicar_lista_desplegable(form, field_name, tipo, label=None):
    """Convierte CharField+Select en ChoiceField con opciones reales de OpcionLista."""
    opciones = _opciones(tipo)
    valor_actual = ''
    if form.is_bound:
        valor_actual = form.data.get(field_name, '') or ''
    elif form.instance and getattr(form.instance, field_name, None):
        valor_actual = getattr(form.instance, field_name) or ''
    # Si hay un valor guardado que ya no está en la lista, lo conservamos visible
    valores = {v for v, _ in opciones}
    if valor_actual and valor_actual not in valores:
        opciones.append((valor_actual, valor_actual))

    field = forms.ChoiceField(
        choices=opciones,
        required=False,
        label=label or form.fields[field_name].label,
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    form.fields[field_name] = field
    form.fields[field_name].widget.choices = opciones


class CotizacionForm(forms.ModelForm):
    cliente_existente = forms.ModelChoiceField(
        queryset=Cliente.objects.filter(activo=True),
        required=False,
        label='Cliente registrado',
        empty_label='— Nuevo cliente / escribir manualmente —',
        widget=forms.Select(attrs={'class': 'form-select', 'id': 'id_cliente_existente'}),
    )

    class Meta:
        model = Cotizacion
        fields = [
            'cliente_nombre',
            'cliente_ruc',
            'cliente_contacto',
            'cliente_cargo',
            'cliente_email',
            'cliente_telefono',
            'cliente_direccion',
            'cliente_ciudad',
            'descripcion_proceso',
            'presupuesto',
            'preventa_responsable',
            'linea_negocio',
            'marca',
            'tipo_proyecto',
            'forma_facturacion',
            'tiempo_entrega',
            'forma_pago',
            'garantia',
            'validez_oferta',
            'nota',
        ]
        widgets = {
            'descripcion_proceso': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ej. proceso SERCOP, referencia interna…',
            }),
            'presupuesto': forms.TextInput(attrs={'class': 'form-control'}),
            'preventa_responsable': forms.Select(attrs={'class': 'form-select'}),
            'linea_negocio': forms.Select(attrs={'class': 'form-select'}),
            'marca': forms.Select(attrs={'class': 'form-select'}),
            'tipo_proyecto': forms.Select(attrs={'class': 'form-select'}),
            'cliente_nombre': forms.TextInput(attrs={'class': 'form-control', 'id': 'id_cliente_nombre'}),
            'cliente_ruc': forms.TextInput(attrs={'class': 'form-control', 'id': 'id_cliente_ruc'}),
            'cliente_direccion': forms.TextInput(attrs={'class': 'form-control', 'id': 'id_cliente_direccion'}),
            'cliente_ciudad': forms.TextInput(attrs={'class': 'form-control', 'id': 'id_cliente_ciudad'}),
            'cliente_telefono': forms.TextInput(attrs={'class': 'form-control', 'id': 'id_cliente_telefono'}),
            'cliente_email': forms.EmailInput(attrs={'class': 'form-control', 'id': 'id_cliente_email'}),
            'cliente_contacto': forms.TextInput(attrs={'class': 'form-control', 'id': 'id_cliente_contacto'}),
            'cliente_cargo': forms.TextInput(attrs={'class': 'form-control', 'id': 'id_cliente_cargo'}),
            'forma_facturacion': forms.TextInput(attrs={'class': 'form-control'}),
            'tiempo_entrega': forms.TextInput(attrs={'class': 'form-control'}),
            'forma_pago': forms.TextInput(attrs={'class': 'form-control'}),
            'garantia': forms.TextInput(attrs={'class': 'form-control'}),
            'validez_oferta': forms.TextInput(attrs={'class': 'form-control'}),
            'nota': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }
        labels = {
            'descripcion_proceso': 'Proceso asociado',
            'presupuesto': 'Presupuesto',
            'preventa_responsable': 'Preventa responsable',
            'linea_negocio': 'Línea de negocio',
            'marca': 'Marca',
            'tipo_proyecto': 'Tipo de proyecto',
            'cliente_nombre': 'Cliente / Razón social',
            'cliente_ruc': 'RUC',
            'cliente_direccion': 'Dirección',
            'cliente_ciudad': 'Ciudad',
            'cliente_telefono': 'Teléfono',
            'cliente_email': 'E-mail',
            'cliente_contacto': 'Atención / Contacto',
            'cliente_cargo': 'Cargo',
            'forma_facturacion': 'Forma de facturación',
            'tiempo_entrega': 'Tiempo de entrega',
            'forma_pago': 'Forma de pago',
            'garantia': 'Garantía',
            'validez_oferta': 'Validez de la oferta',
            'nota': 'Nota',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _aplicar_lista_desplegable(self, 'preventa_responsable', OpcionLista.Tipo.PREVENTA)
        _aplicar_lista_desplegable(self, 'linea_negocio', OpcionLista.Tipo.LINEA)
        _aplicar_lista_desplegable(self, 'marca', OpcionLista.Tipo.MARCA)
        _aplicar_lista_desplegable(self, 'tipo_proyecto', OpcionLista.Tipo.TIPO_PROYECTO)
        self.fields['nota'].help_text = (
            'La cotización no se elimina: el número ya se usó y el correlativo continúa.'
        )

    def save(self, commit=True):
        instance = super().save(commit=False)
        cliente = self.cleaned_data.get('cliente_existente')

        if not cliente and instance.cliente_ruc:
            cliente = Cliente.objects.filter(
                ruc_fingerprint=huella_ruc(instance.cliente_ruc),
            ).first()
        if not cliente and instance.cliente_nombre:
            cliente = Cliente.objects.filter(
                razon_social__iexact=instance.cliente_nombre,
                activo=True,
            ).first()

        if cliente:
            cliente.razon_social = instance.cliente_nombre
            cliente.ruc = instance.cliente_ruc or cliente.ruc
            cliente.direccion = instance.cliente_direccion
            cliente.ciudad = instance.cliente_ciudad
            cliente.telefono = instance.cliente_telefono
            cliente.email = instance.cliente_email
            cliente.contacto = instance.cliente_contacto
            cliente.cargo = instance.cliente_cargo
            if commit:
                cliente.save()
        else:
            cliente = Cliente(
                razon_social=instance.cliente_nombre,
                ruc=instance.cliente_ruc,
                direccion=instance.cliente_direccion,
                ciudad=instance.cliente_ciudad,
                telefono=instance.cliente_telefono,
                email=instance.cliente_email,
                contacto=instance.cliente_contacto,
                cargo=instance.cliente_cargo,
            )
            if commit:
                cliente.save()

        instance.cliente = cliente
        if commit:
            instance.save()
        return instance


class CostosAdicionalesForm(forms.ModelForm):
    costo_importacion = forms.DecimalField(
        label='Importación',
        min_value=Decimal('0.00'),
        max_digits=12,
        decimal_places=2,
        help_text='Se distribuye proporcionalmente al precio de lista de los ítems.',
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'step': '0.01',
            'min': '0',
        }),
    )
    costo_nacionalizacion = forms.DecimalField(
        label='Costo de nacionalización',
        min_value=Decimal('0.00'),
        max_digits=12,
        decimal_places=2,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'step': '0.01',
            'min': '0',
        }),
    )

    class Meta:
        model = Cotizacion
        fields = ['costo_importacion', 'costo_nacionalizacion']


class CotizacionIngresoCostoForm(forms.Form):
    cotizacion = forms.ModelChoiceField(
        queryset=Cotizacion.objects.all(),
        label='Cotización',
        empty_label='Selecciona una cotización',
        widget=forms.Select(attrs={'class': 'form-select'}),
    )


class DetalleCotizacionForm(forms.ModelForm):
    crear_item = forms.BooleanField(
        required=False,
        label='Registrar un nuevo ítem en el catálogo',
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input', 'id': 'id_crear_item'}),
    )
    margen_porcentaje = forms.DecimalField(
        label='Margen (%)',
        min_value=0,
        max_value=999,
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
            'unidad',
            'preventa_responsable',
            'linea_negocio',
            'marca',
            'tipo_proyecto',
            'mano_obra',
            'movilizacion',
            'materiales_instalacion',
            'otros',
        ]
        widgets = {
            'item': forms.Select(attrs={'class': 'form-select', 'id': 'id_detalle_item'}),
            'cantidad': forms.NumberInput(attrs={'class': 'form-control', 'min': '1'}),
            'unidad': forms.TextInput(attrs={'class': 'form-control'}),
            'preventa_responsable': forms.Select(attrs={'class': 'form-select'}),
            'linea_negocio': forms.Select(attrs={'class': 'form-select'}),
            'marca': forms.Select(attrs={'class': 'form-select'}),
            'tipo_proyecto': forms.Select(attrs={'class': 'form-select'}),
            'mano_obra': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'movilizacion': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'materiales_instalacion': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'otros': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
        }
        labels = {
            'item': 'Ítem / Descripción',
            'cantidad': 'Cantidad',
            'unidad': 'Unidad',
            'preventa_responsable': 'Preventa responsable',
            'linea_negocio': 'Línea de negocio',
            'marca': 'Marca',
            'tipo_proyecto': 'Tipo de proyecto',
            'mano_obra': 'Mano de obra',
            'movilizacion': 'Movilización',
            'materiales_instalacion': 'Materiales de instalación',
            'otros': 'Otros costos',
        }
        help_texts = {
            'item': 'El modelo del catálogo se incorpora automáticamente a la descripción.',
        }

    def __init__(self, *args, user=None, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)
        self.fields['item'].required = False
        if self.instance and self.instance.pk:
            self.fields.pop('crear_item')
        self.fields['item'].queryset = Item.objects.select_related('proveedor', 'categoria').order_by('nombre')
        self.fields['item'].label_from_instance = lambda obj: (
            f'{obj.nombre} — {obj.modelo}' if obj.modelo else obj.nombre
        )
        _aplicar_lista_desplegable(self, 'preventa_responsable', OpcionLista.Tipo.PREVENTA)
        _aplicar_lista_desplegable(self, 'linea_negocio', OpcionLista.Tipo.LINEA)
        _aplicar_lista_desplegable(self, 'marca', OpcionLista.Tipo.MARCA)
        _aplicar_lista_desplegable(self, 'tipo_proyecto', OpcionLista.Tipo.TIPO_PROYECTO)

        es_admin = bool(
            user and (getattr(user, 'is_superuser', False) or getattr(user, 'rol', '') == 'ADMINISTRADOR')
        )
        if not es_admin:
            self.fields['margen_porcentaje'].initial = MARGEN_DEFAULT * 100
            self.fields['margen_porcentaje'].disabled = True
            self.fields['margen_porcentaje'].help_text = 'Solo el administrador puede variar el margen (62%).'

        if self.instance and self.instance.pk:
            self.fields['margen_porcentaje'].initial = self.instance.margen_porcentaje

    def clean(self):
        cleaned = super().clean()
        if not cleaned.get('crear_item') and not cleaned.get('item'):
            self.add_error('item', 'Selecciona un ítem existente o registra uno nuevo.')
        es_admin = bool(
            self.user
            and (getattr(self.user, 'is_superuser', False) or getattr(self.user, 'rol', '') == 'ADMINISTRADOR')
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
