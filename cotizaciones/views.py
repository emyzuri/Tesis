import csv
import os
from io import BytesIO

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.core.exceptions import PermissionDenied
from django.core.files.base import ContentFile
from django.db import transaction
from django.db.models import Q
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import get_template
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST
from django.views.generic import CreateView, DetailView, FormView, ListView, UpdateView

from autenticacion.permissions import AsesorRequiredMixin
from catalogos.forms import ItemForm

from .forms import (
    AdjudicarCotizacionForm,
    ClienteSeguroForm,
    CotizacionIngresoCostoForm,
    CostosAdicionalesForm,
    DetalleCotizacionForm,
)
from .costing import preparar_resumen_costos
from .models import Cliente, Cotizacion, DetalleCotizacion


def _es_admin(user):
    return bool(user.is_superuser or getattr(user, 'rol', '') == 'ADMINISTRADOR')


def _es_ventas(user):
    return bool(
        user.is_superuser
        or getattr(user, 'rol', '') in ('ASESOR', 'ADMINISTRADOR', 'JEFE_VENTAS')
    )


def _marcar_pendiente(cotizacion):
    """Al editar ítems / datos, la cotización vuelve a Pendiente."""
    if cotizacion.estado != Cotizacion.Estado.PENDIENTE:
        cotizacion.estado = Cotizacion.Estado.PENDIENTE
        cotizacion.adjudicado_a = ''
        cotizacion.fecha_adjudicacion = None
        cotizacion.save(update_fields=['estado', 'adjudicado_a', 'fecha_adjudicacion'])


def _descripcion_con_modelo(item, modelo=None):
    modelo = (modelo or item.modelo or '').strip()
    nombre = item.nombre.strip()
    if modelo and modelo.lower() not in nombre.lower():
        return f'{nombre} — Modelo: {modelo}'
    return nombre


def _link_callback(uri, rel):
    """Resuelve rutas locales para imágenes en xhtml2pdf."""
    if uri.startswith(settings.MEDIA_URL):
        path = os.path.join(settings.MEDIA_ROOT, uri.replace(settings.MEDIA_URL, ''))
    elif uri.startswith(settings.STATIC_URL):
        path = os.path.join(settings.BASE_DIR, 'static', uri.replace(settings.STATIC_URL, ''))
    else:
        path = os.path.join(settings.BASE_DIR, uri.lstrip('/'))
    if os.path.isfile(path):
        return path
    return uri


class CostosListView(AsesorRequiredMixin, ListView):
    model = Cotizacion
    template_name = 'cotizaciones/costos_list.html'
    context_object_name = 'cotizaciones'
    paginate_by = 25

    def get_queryset(self):
        qs = Cotizacion.objects.all().order_by('-fecha_creacion')
        q = self.request.GET.get('q', '').strip()
        estado = self.request.GET.get('estado', '').strip()
        asesor_id = self.request.GET.get('asesor', '').strip()
        if q:
            qs = qs.filter(
                Q(numero_cotizacion__icontains=q)
                | Q(cliente_nombre__icontains=q)
                | Q(descripcion_proceso__icontains=q)
            )
        if estado in {value for value, _ in Cotizacion.Estado.choices}:
            qs = qs.filter(estado=estado)
        if asesor_id.isdigit():
            qs = qs.filter(asesor_id=int(asesor_id))
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['cotizaciones_editables'] = list(context['cotizaciones'])
        context['q'] = self.request.GET.get('q', '')
        context['estado'] = self.request.GET.get('estado', '')
        context['estados'] = Cotizacion.Estado.choices
        context['asesor_id'] = self.request.GET.get('asesor', '')
        return context


class IngresarCostoView(AsesorRequiredMixin, FormView):
    template_name = 'cotizaciones/nuevo_costo.html'
    form_class = CotizacionIngresoCostoForm
    success_url = '/'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.setdefault(
            'detalle_form',
            DetalleCotizacionForm(user=self.request.user, prefix='detalle'),
        )
        context.setdefault('nuevo_item_form', ItemForm(prefix='nuevo'))
        return context

    def post(self, request, *args, **kwargs):
        cotizacion_form = self.get_form()
        detalle_form = DetalleCotizacionForm(
            request.POST,
            user=request.user,
            prefix='detalle',
        )
        nuevo_item_form = ItemForm(request.POST, prefix='nuevo')

        if not cotizacion_form.is_valid() or not detalle_form.is_valid():
            return self.render_to_response(self.get_context_data(
                form=cotizacion_form,
                detalle_form=detalle_form,
                nuevo_item_form=nuevo_item_form,
            ))

        cotizacion = cotizacion_form.cleaned_data['cotizacion']
        if detalle_form.cleaned_data.get('crear_item') and not nuevo_item_form.is_valid():
            return self.render_to_response(self.get_context_data(
                form=cotizacion_form,
                detalle_form=detalle_form,
                nuevo_item_form=nuevo_item_form,
            ))

        item = detalle_form.cleaned_data.get('item')
        with transaction.atomic():
            if detalle_form.cleaned_data.get('crear_item'):
                item = nuevo_item_form.save()

            detalle = detalle_form.save(commit=False)
            detalle.cotizacion = cotizacion
            detalle.item = item
            detalle.orden = cotizacion.detalles.count() + 1
            detalle.modelo = item.modelo or ''
            detalle.descripcion = _descripcion_con_modelo(item)
            if not detalle_form.cleaned_data.get('unidad'):
                detalle.unidad = item.unidad or 'u.'
            if not detalle_form.cleaned_data.get('marca'):
                detalle.marca = item.marca or cotizacion.marca
            if not detalle_form.cleaned_data.get('linea_negocio') and item.categoria:
                detalle.linea_negocio = item.categoria.nombre
            if not detalle_form.cleaned_data.get('preventa_responsable'):
                detalle.preventa_responsable = cotizacion.preventa_responsable
            if not detalle_form.cleaned_data.get('tipo_proyecto'):
                detalle.tipo_proyecto = cotizacion.tipo_proyecto
            detalle.proveedor_nombre = item.proveedor.nombre
            detalle.precio_lista = item.costo
            detalle.margen = detalle_form.cleaned_data['margen']
            detalle.recalcular()
            detalle.save()
            _marcar_pendiente(cotizacion)

        messages.success(
            request,
            'Nuevo ítem creado y agregado.' if detalle_form.cleaned_data.get('crear_item')
            else 'Ítem agregado.',
        )
        return redirect('hoja_costos', pk=cotizacion.pk)


class HojaCostosView(AsesorRequiredMixin, SuccessMessageMixin, UpdateView):
    model = Cotizacion
    form_class = CostosAdicionalesForm
    template_name = 'cotizaciones/hoja_costos.html'
    context_object_name = 'cotizacion'
    success_message = 'Costos de importación y nacionalización guardados.'

    def get_queryset(self):
        return Cotizacion.objects.select_related('asesor').prefetch_related(
            'detalles__item__proveedor',
        )

    def get_success_url(self):
        return reverse('hoja_costos', kwargs={'pk': self.object.pk})

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        detalles = list(
            self.object.detalles.select_related('item', 'item__proveedor').all()
        )
        context['detalles_costos'] = detalles
        context['resumen_costos'] = preparar_resumen_costos(self.object, detalles)
        context['subtotal'] = self.object.subtotal
        context['iva'] = self.object.iva
        context['total'] = self.object.total
        context['es_ventas'] = _es_ventas(self.request.user)
        context['puede_editar_items'] = _es_ventas(self.request.user)
        return context


class CotizacionDetailView(LoginRequiredMixin, DetailView):
    model = Cotizacion
    template_name = 'cotizaciones/cotizacion_detail.html'
    context_object_name = 'cotizacion'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        form = DetalleCotizacionForm(
            user=self.request.user,
            initial={
                'preventa_responsable': self.object.preventa_responsable,
                'linea_negocio': self.object.linea_negocio,
                'marca': self.object.marca,
                'tipo_proyecto': self.object.tipo_proyecto,
            },
        )
        context['form'] = form
        context['form_adjudicar'] = AdjudicarCotizacionForm(
            initial={
                'adjudicado_a': self.object.adjudicado_a
                or self.object.asesor.get_full_name()
                or self.object.asesor.username
            }
        )
        context['nuevo_item_form'] = ItemForm(prefix='nuevo')
        context['subtotal'] = self.object.subtotal
        context['iva'] = self.object.iva
        context['total'] = self.object.total
        context['es_admin'] = _es_admin(self.request.user)
        context['es_ventas'] = _es_ventas(self.request.user)
        context['mostrar_form_item'] = self.request.GET.get('agregar_item') == '1'
        context['puede_editar_items'] = _es_ventas(self.request.user)
        return context


class DetalleCotizacionCreateView(AsesorRequiredMixin, CreateView):
    model = DetalleCotizacion
    form_class = DetalleCotizacionForm

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.setdefault('cotizacion', get_object_or_404(Cotizacion, pk=self.kwargs['pk']))
        context.setdefault('nuevo_item_form', ItemForm(prefix='nuevo'))
        return context

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def form_valid(self, form):
        cotizacion = get_object_or_404(Cotizacion, pk=self.kwargs['pk'])

        item = form.cleaned_data.get('item')
        nuevo_item_form = None
        if form.cleaned_data.get('crear_item'):
            nuevo_item_form = ItemForm(self.request.POST, prefix='nuevo')
            if not nuevo_item_form.is_valid():
                return render(
                    self.request,
                    'cotizaciones/cotizacion_detail.html',
                    self._invalid_context(cotizacion, form, nuevo_item_form),
                )

        with transaction.atomic():
            if form.cleaned_data.get('crear_item'):
                item = nuevo_item_form.save()
            form.instance.cotizacion = cotizacion
            form.instance.item = item
            form.instance.orden = cotizacion.detalles.count() + 1
            form.instance.modelo = item.modelo or ''
            form.instance.descripcion = _descripcion_con_modelo(item)
            if not form.cleaned_data.get('unidad'):
                form.instance.unidad = item.unidad or 'u.'
            if not form.cleaned_data.get('marca'):
                form.instance.marca = item.marca or cotizacion.marca
            if not form.cleaned_data.get('linea_negocio') and item.categoria:
                form.instance.linea_negocio = item.categoria.nombre
            if not form.cleaned_data.get('preventa_responsable'):
                form.instance.preventa_responsable = cotizacion.preventa_responsable
            if not form.cleaned_data.get('tipo_proyecto'):
                form.instance.tipo_proyecto = cotizacion.tipo_proyecto
            form.instance.proveedor_nombre = item.proveedor.nombre
            form.instance.precio_lista = item.costo
            form.instance.margen = form.cleaned_data['margen']
            form.instance.recalcular()
            response = super().form_valid(form)
            _marcar_pendiente(cotizacion)
            messages.success(
                self.request,
                (
                    'Nuevo ítem creado y agregado.'
                    if nuevo_item_form
                    else 'Ítem agregado.'
                ) + ' La cotización queda en Pendiente.',
            )
        return response

    def form_invalid(self, form):
        cotizacion = get_object_or_404(Cotizacion, pk=self.kwargs['pk'])
        nuevo_item_form = ItemForm(
            self.request.POST if self.request.method == 'POST' else None,
            prefix='nuevo',
        )
        return render(
            self.request,
            'cotizaciones/cotizacion_detail.html',
            self._invalid_context(cotizacion, form, nuevo_item_form),
        )

    def _invalid_context(self, cotizacion, form, nuevo_item_form):
        return {
            'cotizacion': cotizacion,
            'form': form,
            'nuevo_item_form': nuevo_item_form,
            'form_adjudicar': AdjudicarCotizacionForm(),
            'subtotal': cotizacion.subtotal,
            'iva': cotizacion.iva,
            'total': cotizacion.total,
            'es_admin': _es_admin(self.request.user),
            'es_ventas': _es_ventas(self.request.user),
            'puede_editar_items': True,
            'mostrar_form_item': True,
        }

    def get_success_url(self):
        return reverse('detalle_cotizacion', kwargs={'pk': self.kwargs['pk']})


class DetalleCotizacionUpdateView(AsesorRequiredMixin, UpdateView):
    model = DetalleCotizacion
    form_class = DetalleCotizacionForm
    template_name = 'cotizaciones/detalle_form.html'
    pk_url_kwarg = 'detalle_pk'

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def get_queryset(self):
        return DetalleCotizacion.objects.select_related('cotizacion', 'item')

    def form_valid(self, form):
        cotizacion = self.object.cotizacion

        item = form.cleaned_data['item']
        form.instance.modelo = item.modelo or ''
        form.instance.descripcion = _descripcion_con_modelo(item)
        if not form.cleaned_data.get('unidad'):
            form.instance.unidad = item.unidad or 'u.'
        if not form.cleaned_data.get('marca'):
            form.instance.marca = item.marca or cotizacion.marca
        form.instance.proveedor_nombre = item.proveedor.nombre
        form.instance.precio_lista = item.costo
        form.instance.margen = form.cleaned_data['margen']
        form.instance.recalcular()
        response = super().form_valid(form)
        _marcar_pendiente(cotizacion)
        messages.success(self.request, 'Ítem actualizado. La cotización volvió a Pendiente.')
        return response

    def get_success_url(self):
        return reverse('detalle_cotizacion', kwargs={'pk': self.object.cotizacion_id})

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['cotizacion'] = self.object.cotizacion
        return ctx


@login_required
@require_POST
def eliminar_detalle_cotizacion(request, detalle_pk):
    if not _es_ventas(request.user):
        raise PermissionDenied
    detalle = get_object_or_404(DetalleCotizacion.objects.select_related('cotizacion'), pk=detalle_pk)
    cotizacion = detalle.cotizacion
    detalle.delete()
    _marcar_pendiente(cotizacion)
    messages.success(request, 'Ítem eliminado. La cotización quedó en Pendiente.')
    return redirect('detalle_cotizacion', pk=cotizacion.pk)


@login_required
@require_POST
def guardar_cotizacion_pendiente(request, pk):
    """Confirma guardar la cotización en estado Pendiente (flujo explícito)."""
    if not _es_ventas(request.user):
        raise PermissionDenied
    cotizacion = get_object_or_404(Cotizacion, pk=pk)
    if cotizacion.estado in (Cotizacion.Estado.ADJUDICADA, Cotizacion.Estado.RECHAZADA):
        messages.error(request, 'Esta cotización ya está cerrada.')
        return redirect('detalle_cotizacion', pk=pk)
    cotizacion.estado = Cotizacion.Estado.PENDIENTE
    cotizacion.save(update_fields=['estado'])
    messages.success(
        request,
        f'{cotizacion.numero_cotizacion} guardada en Pendiente. '
        'El número no se elimina; el correlativo continúa.',
    )
    return redirect('lista_costos')


@login_required
@require_POST
def cambiar_estado_cotizacion(request, pk, nuevo_estado):
    if not _es_admin(request.user):
        raise PermissionDenied

    cotizacion = get_object_or_404(Cotizacion, pk=pk)
    estados_validos = {c.value for c in Cotizacion.Estado}
    if nuevo_estado not in estados_validos:
        messages.error(request, 'Estado no válido.')
        return redirect('detalle_cotizacion', pk=pk)

    if nuevo_estado == Cotizacion.Estado.ADJUDICADA:
        form = AdjudicarCotizacionForm(request.POST)
        if not form.is_valid():
            messages.error(request, 'Debes indicar a quién se adjudica la cotización.')
            return redirect('detalle_cotizacion', pk=pk)
        cotizacion.adjudicado_a = form.cleaned_data['adjudicado_a']
        cotizacion.fecha_adjudicacion = timezone.now()
    elif cotizacion.estado == Cotizacion.Estado.ADJUDICADA and nuevo_estado != Cotizacion.Estado.ADJUDICADA:
        cotizacion.adjudicado_a = ''
        cotizacion.fecha_adjudicacion = None

    cotizacion.estado = nuevo_estado
    cotizacion.save()
    messages.success(request, f'La cotización quedó como {cotizacion.get_estado_display()}.')
    return redirect('detalle_cotizacion', pk=pk)


@login_required
def exportar_cotizacion_pdf(request, pk):
    from xhtml2pdf import pisa

    cotizacion = get_object_or_404(Cotizacion, pk=pk)
    detalles = cotizacion.detalles.select_related('item', 'item__proveedor').all()

    logo_path = os.path.join(settings.BASE_DIR, 'static', 'img', 'logo_frecanval.png')
    firma_path = os.path.join(settings.BASE_DIR, 'static', 'img', 'firma_frecanval.png')

    template = get_template('cotizaciones/cotizacion_pdf.html')
    html = template.render({
        'cotizacion': cotizacion,
        'detalles': detalles,
        'subtotal': cotizacion.subtotal,
        'iva': cotizacion.iva,
        'total': cotizacion.total,
        'logo_src': logo_path if os.path.isfile(logo_path) else '',
        'firma_src': firma_path if os.path.isfile(firma_path) else '',
    })

    filename = cotizacion.numero_cotizacion or f'cotizacion_{cotizacion.pk}'
    result = BytesIO()
    pdf = pisa.CreatePDF(html, dest=result, link_callback=_link_callback)
    if pdf.err:
        return HttpResponse('Error al generar el PDF de la cotización.', status=500)

    pdf_bytes = result.getvalue()
    cotizacion.archivo_pdf.save(f'{filename}.pdf', ContentFile(pdf_bytes), save=True)

    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="{filename}.pdf"'
    response.write(pdf_bytes)
    return response


@login_required
def exportar_cotizaciones_excel(request):
    qs = Cotizacion.objects.select_related('asesor', 'cliente').order_by('-fecha_creacion')
    estado = request.GET.get('estado', '').strip()
    q = request.GET.get('q', '').strip()
    asesor_id = request.GET.get('asesor', '').strip()

    if estado:
        qs = qs.filter(estado=estado)
    if asesor_id.isdigit():
        qs = qs.filter(asesor_id=int(asesor_id))
    if q:
        qs = qs.filter(
            Q(numero_cotizacion__icontains=q)
            | Q(cliente_nombre__icontains=q)
            | Q(cliente_ruc__icontains=q)
            | Q(adjudicado_a__icontains=q)
        )

    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = 'attachment; filename="cotizaciones_frecanval.csv"'
    response.write('\ufeff')
    writer = csv.writer(response, delimiter=';')
    writer.writerow([
        'Numero', 'Fecha', 'Asesor', 'Cliente', 'RUC', 'Proceso asociado', 'Estado',
        'Adjudicada a', 'Subtotal', 'IVA', 'Total', 'PDF',
    ])
    for c in qs:
        writer.writerow([
            c.numero_cotizacion,
            c.fecha_creacion.strftime('%d/%m/%Y %H:%M'),
            c.asesor.get_full_name() or c.asesor.username,
            c.cliente_nombre,
            c.cliente_ruc,
            c.descripcion_proceso,
            c.get_estado_display(),
            c.adjudicado_a,
            f'{c.subtotal}',
            f'{c.iva}',
            f'{c.total}',
            c.archivo_pdf.url if c.archivo_pdf else '',
        ])
    return response


class RepositorioPdfListView(LoginRequiredMixin, ListView):
    model = Cotizacion
    template_name = 'cotizaciones/repositorio_pdfs.html'
    context_object_name = 'cotizaciones'
    paginate_by = 15

    def get_queryset(self):
        qs = (
            Cotizacion.objects.exclude(archivo_pdf='')
            .exclude(archivo_pdf=None)
            .order_by('-fecha_creacion')
        )
        q = self.request.GET.get('q', '').strip()
        anio = self.request.GET.get('anio', '').strip()
        if q:
            qs = qs.filter(
                Q(numero_cotizacion__icontains=q)
                | Q(cliente_nombre__icontains=q)
            )
        if anio.isdigit():
            qs = qs.filter(fecha_creacion__year=int(anio))
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['q'] = self.request.GET.get('q', '')
        ctx['anio'] = self.request.GET.get('anio', '')
        ctx['es_admin'] = _es_admin(self.request.user)
        return ctx


repositorio_pdfs = RepositorioPdfListView.as_view()


@login_required
@require_GET
def api_cliente_detalle(request, pk):
    cliente = get_object_or_404(Cliente, pk=pk, activo=True)
    return JsonResponse({
        'id': cliente.id,
        'razon_social': cliente.razon_social,
        'ruc': cliente.ruc,
        'direccion': cliente.direccion,
        'ciudad': cliente.ciudad,
        'telefono': cliente.telefono,
        'email': cliente.email,
        'contacto': cliente.contacto,
        'cargo': cliente.cargo,
    })


@login_required
def crear_cliente_seguro(request):
    form = ClienteSeguroForm(request.POST if request.method == 'POST' else None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Cliente guardado. El teléfono se cifra al almacenarse.')
        return redirect('crear_cliente_seguro')

    return render(request, 'cotizaciones/crear_cliente_seguro.html', {'form': form})
