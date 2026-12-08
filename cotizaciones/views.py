import csv
import os
from decimal import Decimal
from io import BytesIO

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.files.base import ContentFile
from django.db.models import Q, Sum
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import get_template
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST
from django.views.generic import CreateView, DetailView, ListView, UpdateView

from autenticacion.permissions import AsesorRequiredMixin, AvisoFormularioMixin
from autenticacion.roles import codigo_rol
from catalogos.historial import items_vigentes

from .forms import AdjudicarCotizacionForm, CotizacionForm, DetalleCotizacionForm
from .models import MARGEN_DEFAULT, Cliente, Cotizacion, DetalleCotizacion
from .totales import aplicar_totales_cotizacion


def _es_admin(user):
    return bool(user.is_superuser or codigo_rol(user) == 'ADMINISTRADOR')


def _items_catalogo():
    """Datos del catálogo que usa el cálculo en vivo del formulario de ítems."""
    return [
        {
            'id': item.id,
            'nombre': item.nombre_item,
            'modelo': item.modelo_item,
            'marca': item.marca_item,
            'unidad': item.unidad_item,
            'costo': str(item.costo_item),
            'stock': item.stock_item,
            'proveedor': item.proveedor.nombre_proveedor if item.proveedor_id else '',
            'categoria': item.categoria.nombre if item.categoria_id else '',
        }
        for item in items_vigentes().select_related(
            'proveedor', 'categoria', 'modelo__marca', 'unidad',
        ).order_by('nombre_item')
    ]


def faltantes_stock(cotizacion):
    """Suma lo cotizado de cada ítem y lo compara con el stock actual de bodega."""
    acumulado = {}
    detalles = DetalleCotizacion.objects.filter(cotizacion=cotizacion).select_related(
        'item__proveedor', 'item__modelo__marca', 'item__unidad',
    )
    for detalle in detalles:
        if not detalle.item_id:
            continue
        dato = acumulado.get(detalle.item_id)
        if dato is None:
            dato = {
                'item_id': detalle.item_id,
                'nombre': detalle.item.nombre_item,
                'pedido': 0,
                'stock': detalle.item.stock_item,
            }
            acumulado[detalle.item_id] = dato
        dato['pedido'] += detalle.cantidad
    faltantes = []
    for dato in acumulado.values():
        falta = dato['pedido'] - dato['stock']
        if falta > 0:
            dato['falta'] = falta
            faltantes.append(dato)
    return faltantes


def texto_faltante(faltante):
    nombre = faltante['nombre']
    falta = faltante['falta']
    if falta == 1:
        return f'Falta 1 {nombre}. Hay que pedirlo para completar el stock.'
    return f'Faltan {falta} {nombre}. Hay que pedirlos para completar el stock.'


def _avisar_faltante(request, cotizacion, item):
    for faltante in faltantes_stock(cotizacion):
        if faltante['item_id'] == item.pk:
            messages.warning(request, texto_faltante(faltante))
            return


def _contexto_detalle(request, cotizacion, form, mostrar_form_item=False):
    es_ventas = _es_ventas(request.user)
    return {
        'cotizacion': cotizacion,
        'form': form,
        'form_adjudicar': AdjudicarCotizacionForm(
            initial={
                'adjudicado_a': cotizacion.adjudicado_a
                or cotizacion.asesor.get_full_name()
                or cotizacion.asesor.username
            }
        ),
        'subtotal': cotizacion.subtotal,
        'iva': cotizacion.iva,
        'total': cotizacion.total,
        'es_admin': _es_admin(request.user),
        'es_ventas': es_ventas,
        'puede_editar_items': (
            es_ventas
            and cotizacion.estado_cotizacion not in (
                Cotizacion.Estado.ADJUDICADA,
                Cotizacion.Estado.RECHAZADA,
            )
        ),
        'mostrar_form_item': mostrar_form_item,
        'items_catalogo': _items_catalogo(),
        'margen_default': MARGEN_DEFAULT * 100,
        'faltantes_stock': faltantes_stock(cotizacion),
    }


def _es_ventas(user):
    return bool(
        user.is_superuser
        or codigo_rol(user) in ('VENDEDOR', 'ADMINISTRADOR')
    )


def _marcar_pendiente(cotizacion):
    """Al editar ítems / datos, la cotización vuelve a Pendiente."""
    if cotizacion.estado_cotizacion != Cotizacion.Estado.PENDIENTE:
        cotizacion.estado_cotizacion = Cotizacion.Estado.PENDIENTE
        cotizacion.adjudicado_a = ''
        cotizacion.fecha_adjudicacion = None
        cotizacion.save(update_fields=['estado_cotizacion', 'adjudicado_a', 'fecha_adjudicacion'])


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


class CotizacionListView(LoginRequiredMixin, ListView):
    model = Cotizacion
    template_name = 'cotizaciones/cotizacion_list.html'
    context_object_name = 'cotizaciones'
    paginate_by = 6

    def get_queryset(self):
        qs = Cotizacion.objects.select_related('asesor', 'cliente').prefetch_related(
            'detalles__item__modelo__marca',
            'detalles__item__unidad',
            'detalles__item__proveedor',
        )
        estado = self.request.GET.get('estado', '').strip()
        q = self.request.GET.get('q', '').strip()
        asesor_id = self.request.GET.get('asesor', '').strip()

        if estado:
            qs = qs.filter(estado_cotizacion=estado)
        if asesor_id.isdigit():
            qs = qs.filter(asesor_id=int(asesor_id))
        if q:
            qs = qs.filter(
                Q(numero_cotizacion__icontains=q)
                | Q(cliente__razon_social__icontains=q)
                | Q(cliente__ruc__icontains=q)
                | Q(adjudicado_a__icontains=q)
                | Q(descripcion_proceso__icontains=q)
            )
        return qs.order_by('-fecha_creacion')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        from django.contrib.auth import get_user_model

        User = get_user_model()
        context['estados'] = Cotizacion.Estado.choices
        context['asesores'] = User.objects.filter(
            rol__codigo__in=['VENDEDOR', 'ADMINISTRADOR'],
            is_active=True,
        ).order_by('username')
        context['filtros'] = {
            'estado': self.request.GET.get('estado', ''),
            'q': self.request.GET.get('q', ''),
            'asesor': self.request.GET.get('asesor', ''),
        }
        context['es_admin'] = _es_admin(self.request.user)
        for cotizacion in context['cotizaciones']:
            cotizacion.faltantes_stock = faltantes_stock(cotizacion)

        hoy = timezone.localdate()
        del_mes = Cotizacion.objects.filter(
            fecha_creacion__year=hoy.year,
            fecha_creacion__month=hoy.month,
        )
        total_mes = del_mes.count()
        adjudicadas_mes = del_mes.filter(estado_cotizacion=Cotizacion.Estado.ADJUDICADA).count()
        context['kpi'] = {
            'cotizado_mes': del_mes.aggregate(s=Sum('total'))['s'] or Decimal('0.00'),
            'total_mes': total_mes,
            'tasa_adjudicacion': round(adjudicadas_mes * 100 / total_mes, 1) if total_mes else 0,
            'monto_adjudicado_mes': del_mes.filter(
                estado_cotizacion=Cotizacion.Estado.ADJUDICADA
            ).aggregate(s=Sum('total'))['s'] or Decimal('0.00'),
            'pendientes': Cotizacion.objects.filter(estado_cotizacion=Cotizacion.Estado.PENDIENTE).count(),
            'aprobadas': Cotizacion.objects.filter(estado_cotizacion=Cotizacion.Estado.APROBADA).count(),
        }
        return context


class CotizacionCreateView(AsesorRequiredMixin, AvisoFormularioMixin, SuccessMessageMixin, CreateView):
    model = Cotizacion
    form_class = CotizacionForm
    template_name = 'cotizaciones/cotizacion_form.html'
    success_message = (
        'Cotización guardada en estado Pendiente. Ahora agrega los ítems de la propuesta.'
    )

    def form_valid(self, form):
        form.instance.asesor = self.request.user
        form.instance.estado_cotizacion = Cotizacion.Estado.PENDIENTE
        response = super().form_valid(form)
        aplicar_totales_cotizacion(self.object)
        return response

    def get_success_url(self):
        return reverse('detalle_cotizacion', kwargs={'pk': self.object.pk})


class CotizacionUpdateView(AsesorRequiredMixin, AvisoFormularioMixin, SuccessMessageMixin, UpdateView):
    model = Cotizacion
    form_class = CotizacionForm
    template_name = 'cotizaciones/cotizacion_form.html'
    success_message = 'Datos actualizados. La cotización quedó en Pendiente.'

    def form_valid(self, form):
        form.instance.estado_cotizacion = Cotizacion.Estado.PENDIENTE
        form.instance.adjudicado_a = ''
        form.instance.fecha_adjudicacion = None
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('detalle_cotizacion', kwargs={'pk': self.object.pk})

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['es_edicion'] = True
        ctx['detalles'] = self.object.detalles.select_related(
            'item__proveedor', 'item__modelo__marca', 'item__unidad',
        ).all()
        ctx['subtotal'] = self.object.subtotal
        ctx['iva'] = self.object.iva
        ctx['total'] = self.object.total
        return ctx


class CotizacionDetailView(LoginRequiredMixin, DetailView):
    model = Cotizacion
    template_name = 'cotizaciones/cotizacion_detail.html'
    context_object_name = 'cotizacion'

    def get_queryset(self):
        return Cotizacion.objects.select_related('asesor', 'cliente').prefetch_related(
            'detalles__item__proveedor',
            'detalles__item__modelo__marca',
            'detalles__item__unidad',
            'detalles__cuadrilla',
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        form = DetalleCotizacionForm(user=self.request.user)
        context.update(_contexto_detalle(self.request, self.object, form))
        return context


class DetalleCotizacionCreateView(AsesorRequiredMixin, AvisoFormularioMixin, CreateView):
    model = DetalleCotizacion
    form_class = DetalleCotizacionForm

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        kwargs['cotizacion'] = get_object_or_404(Cotizacion, pk=self.kwargs['pk'])
        return kwargs

    def form_valid(self, form):
        cotizacion = form.cotizacion
        if cotizacion.estado_cotizacion in (Cotizacion.Estado.ADJUDICADA, Cotizacion.Estado.RECHAZADA):
            messages.error(self.request, 'No se pueden agregar ítems a una cotización cerrada.')
            return redirect('detalle_cotizacion', pk=cotizacion.pk)

        item = form.cleaned_data['item']
        form.instance.cotizacion = cotizacion
        form.instance.orden = cotizacion.detalles.count() + 1
        form.instance.precio_lista = item.costo_item
        form.instance.margen = form.cleaned_data['margen']
        try:
            form.instance.recalcular()
        except ValidationError as exc:
            form.add_error('cantidad', exc.messages[0] if getattr(exc, 'messages', None) else exc)
            return self.form_invalid(form)

        response = super().form_valid(form)
        aplicar_totales_cotizacion(cotizacion)
        _marcar_pendiente(cotizacion)
        messages.success(self.request, 'Ítem agregado. La cotización queda en Pendiente.')
        _avisar_faltante(self.request, cotizacion, item)
        return response

    def form_invalid(self, form):
        messages.error(self.request, self.mensaje_formulario_invalido)
        cotizacion = get_object_or_404(Cotizacion, pk=self.kwargs['pk'])
        return render(
            self.request,
            'cotizaciones/cotizacion_detail.html',
            _contexto_detalle(self.request, cotizacion, form, mostrar_form_item=True),
        )

    def get_success_url(self):
        return reverse('detalle_cotizacion', kwargs={'pk': self.kwargs['pk']})


class DetalleCotizacionUpdateView(AsesorRequiredMixin, AvisoFormularioMixin, UpdateView):
    model = DetalleCotizacion
    form_class = DetalleCotizacionForm
    template_name = 'cotizaciones/detalle_form.html'
    pk_url_kwarg = 'detalle_pk'

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        kwargs['cotizacion'] = self.object.cotizacion
        return kwargs

    def get_queryset(self):
        return DetalleCotizacion.objects.select_related(
            'cotizacion', 'item__proveedor', 'item__modelo__marca', 'item__unidad', 'cuadrilla',
        )

    def form_valid(self, form):
        cotizacion = self.object.cotizacion
        if cotizacion.estado_cotizacion in (Cotizacion.Estado.ADJUDICADA, Cotizacion.Estado.RECHAZADA):
            messages.error(self.request, 'No se pueden editar ítems de una cotización cerrada.')
            return redirect('detalle_cotizacion', pk=cotizacion.pk)

        item = form.cleaned_data['item']
        form.instance.precio_lista = item.costo_item
        form.instance.margen = form.cleaned_data['margen']
        try:
            form.instance.recalcular()
        except ValidationError as exc:
            form.add_error('cantidad', exc.messages[0] if getattr(exc, 'messages', None) else exc)
            return self.form_invalid(form)
        response = super().form_valid(form)
        aplicar_totales_cotizacion(cotizacion)
        _marcar_pendiente(cotizacion)
        messages.success(self.request, 'Ítem actualizado. La cotización volvió a Pendiente.')
        _avisar_faltante(self.request, cotizacion, item)
        return response

    def get_success_url(self):
        return reverse('detalle_cotizacion', kwargs={'pk': self.object.cotizacion_id})

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['cotizacion'] = self.object.cotizacion
        ctx['items_catalogo'] = _items_catalogo()
        ctx['margen_default'] = MARGEN_DEFAULT * 100
        return ctx


@login_required
@require_POST
def eliminar_detalle_cotizacion(request, detalle_pk):
    if not _es_ventas(request.user):
        raise PermissionDenied
    detalle = get_object_or_404(DetalleCotizacion.objects.select_related('cotizacion'), pk=detalle_pk)
    cotizacion = detalle.cotizacion
    if cotizacion.estado_cotizacion in (Cotizacion.Estado.ADJUDICADA, Cotizacion.Estado.RECHAZADA):
        messages.error(request, 'No se pueden eliminar ítems de una cotización cerrada.')
        return redirect('detalle_cotizacion', pk=cotizacion.pk)
    detalle.delete()
    aplicar_totales_cotizacion(cotizacion)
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
    if cotizacion.estado_cotizacion in (Cotizacion.Estado.ADJUDICADA, Cotizacion.Estado.RECHAZADA):
        messages.error(request, 'Esta cotización ya está cerrada.')
        return redirect('detalle_cotizacion', pk=pk)
    cotizacion.estado_cotizacion = Cotizacion.Estado.PENDIENTE
    cotizacion.save(update_fields=['estado_cotizacion'])
    messages.success(
        request,
        f'{cotizacion.numero_cotizacion} guardada en Pendiente. '
        'El número no se elimina; el correlativo continúa.',
    )
    return redirect('lista_cotizaciones')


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
    elif cotizacion.estado_cotizacion == Cotizacion.Estado.ADJUDICADA and nuevo_estado != Cotizacion.Estado.ADJUDICADA:
        cotizacion.adjudicado_a = ''
        cotizacion.fecha_adjudicacion = None

    observaciones = (request.POST.get('observaciones') or '').strip()
    if observaciones:
        cotizacion.observaciones = observaciones
    cotizacion.estado_cotizacion = nuevo_estado
    cotizacion.save()
    messages.success(request, f'La cotización quedó como {cotizacion.get_estado_cotizacion_display()}.')
    return redirect('detalle_cotizacion', pk=pk)


@login_required
def exportar_cotizacion_pdf(request, pk):
    from xhtml2pdf import pisa

    cotizacion = get_object_or_404(Cotizacion, pk=pk)
    aplicar_totales_cotizacion(cotizacion)
    detalles = cotizacion.detalles.select_related(
        'item__proveedor', 'item__modelo__marca', 'item__unidad',
    ).all()

    logo_path = os.path.join(settings.BASE_DIR, 'static', 'img', 'logo_frecanval_pdf.png')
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
        qs = qs.filter(estado_cotizacion=estado)
    if asesor_id.isdigit():
        qs = qs.filter(asesor_id=int(asesor_id))
    if q:
        qs = qs.filter(
            Q(numero_cotizacion__icontains=q)
            | Q(cliente__razon_social__icontains=q)
            | Q(cliente__ruc__icontains=q)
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
            c.get_estado_cotizacion_display(),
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
    paginate_by = 6

    def get_queryset(self):
        qs = (
            Cotizacion.objects.exclude(archivo_pdf='')
            .exclude(archivo_pdf=None)
            .select_related('asesor', 'cliente')
            .order_by('-fecha_creacion')
        )
        q = self.request.GET.get('q', '').strip()
        anio = self.request.GET.get('anio', '').strip()
        estado = self.request.GET.get('estado', '').strip()
        if q:
            qs = qs.filter(
                Q(numero_cotizacion__icontains=q)
                | Q(cliente__razon_social__icontains=q)
                | Q(descripcion_proceso__icontains=q)
            )
        if anio.isdigit():
            qs = qs.filter(fecha_creacion__year=int(anio))
        if estado:
            qs = qs.filter(estado_cotizacion=estado)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['q'] = self.request.GET.get('q', '')
        ctx['anio'] = self.request.GET.get('anio', '')
        ctx['estado'] = self.request.GET.get('estado', '')
        ctx['estados'] = Cotizacion.Estado.choices
        ctx['es_admin'] = _es_admin(self.request.user)

        con_pdf = Cotizacion.objects.exclude(archivo_pdf='').exclude(archivo_pdf=None)
        anio_actual = timezone.localdate().year
        ctx['anio_actual'] = anio_actual
        ctx['anios'] = sorted(
            {d.year for d in con_pdf.dates('fecha_creacion', 'year')} | {anio_actual},
            reverse=True,
        )
        total_pdfs = con_pdf.count()
        adjudicados = con_pdf.filter(estado_cotizacion=Cotizacion.Estado.ADJUDICADA).count()
        ctx['kpi'] = {
            'total': total_pdfs,
            'anio_actual': con_pdf.filter(fecha_creacion__year=anio_actual).count(),
            'adjudicados': adjudicados,
            'pct_adjudicados': round(adjudicados * 100 / total_pdfs, 1) if total_pdfs else 0,
        }
        return ctx


repositorio_pdfs = RepositorioPdfListView.as_view()


@login_required
@require_GET
def api_cliente_detalle(request, pk):
    cliente = get_object_or_404(
        Cliente.objects.select_related('ciudad__division__pais', 'pais'),
        pk=pk,
        estado_cliente=Cliente.EstadoCliente.ACTIVO,
    )
    pais_id = cliente.pais_id
    division_id = ''
    if cliente.ciudad_id:
        division_id = cliente.ciudad.division_id
        if not pais_id:
            pais_id = cliente.ciudad.division.pais_id
    return JsonResponse({
        'id': cliente.id,
        'razon_social': cliente.razon_social,
        'ruc': cliente.ruc,
        'direccion': cliente.direccion,
        'pais': pais_id or '',
        'division': division_id or '',
        'ciudad': cliente.ciudad_id or '',
        'telefono': cliente.telefono,
        'email': cliente.email,
    })
