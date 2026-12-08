from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.db.models import Count, Q
from django.db.models.deletion import ProtectedError
from django.http import HttpResponseRedirect
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse, reverse_lazy
from django.utils.http import url_has_allowed_host_and_scheme
from django.views import View
from django.views.generic import CreateView, DeleteView, ListView, UpdateView

from autenticacion.permissions import AvisoFormularioMixin, CatalogoWriteRequiredMixin
from autenticacion.roles import codigo_rol

from .forms import CategoriaForm, CuadrillaForm, ItemForm, ProveedorForm
from .historial import activar, activos, dar_de_baja, items_vigentes
from .models import Categoria, Cuadrilla, Item, Proveedor


class AvisoBorradoProtegidoMixin:
    """Evita la pantalla de error cuando el registro ya está en una cotización."""

    def mensaje_borrado_protegido(self):
        return (
            f'No se puede eliminar «{self.object}» porque se está utilizando '
            'en una cotización.'
        )

    def form_valid(self, form):
        try:
            return super().form_valid(form)
        except ProtectedError:
            messages.error(
                self.request,
                self.mensaje_borrado_protegido(),
                extra_tags='popup',
            )
            return HttpResponseRedirect(self.get_success_url())


def _contexto_baja(que):
    return {
        'titulo': 'Dar de baja',
        'aviso': (
            f'El {que} no se borra de la base. Deja de usarse en cotizaciones nuevas '
            'y se conserva para la auditoría. Puedes activarlo otra vez.'
        ),
        'boton': 'Sí, dar de baja',
    }


def _puede_gestionar_catalogo(user):
    """Cualquier perfil autenticado del sistema puede gestionar catálogo."""
    if not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    rol = codigo_rol(user)
    return rol in ('VENDEDOR', 'ADMINISTRADOR')


def _distribucion(queryset, campo, limite=5):
    """Conteo por valor de un campo de texto, con porcentaje y ancho de barra."""
    filas = list(
        queryset.exclude(**{campo: ''})
        .values(campo)
        .annotate(total=Count('id'))
        .order_by('-total', campo)[:limite]
    )
    total = queryset.count()
    maximo = max((f['total'] for f in filas), default=0)
    return [
        {
            'nombre': f[campo],
            'total': f['total'],
            'pct': round(f['total'] * 100 / total, 1) if total else 0,
            'ancho': round(f['total'] * 100 / maximo) if maximo else 0,
        }
        for f in filas
    ]


def _distribucion_ciudad(queryset, limite=5):
    filas = list(
        queryset.exclude(ciudad__isnull=True)
        .values('ciudad__nombre_ciudad')
        .annotate(total=Count('id'))
        .order_by('-total', 'ciudad__nombre_ciudad')[:limite]
    )
    total = queryset.count()
    maximo = max((f['total'] for f in filas), default=0)
    return [
        {
            'nombre': f['ciudad__nombre_ciudad'],
            'total': f['total'],
            'pct': round(f['total'] * 100 / total, 1) if total else 0,
            'ancho': round(f['total'] * 100 / maximo) if maximo else 0,
        }
        for f in filas
    ]


class ProveedorListView(LoginRequiredMixin, ListView):
    model = Proveedor
    template_name = 'catalogos/lista_proveedores.html'
    context_object_name = 'proveedores'
    paginate_by = 6

    def get_queryset(self):
        if self.request.GET.get('ver') == 'bajas':
            qs = Proveedor.objects.exclude(pk__in=activos(Proveedor).values('pk'))
        else:
            qs = activos(Proveedor)
        qs = qs.select_related('ciudad', 'division', 'pais').order_by('nombre_proveedor')
        q = self.request.GET.get('q', '').strip()
        ciudades = [c.strip() for c in self.request.GET.getlist('ciudad') if c.strip()]
        if q:
            qs = qs.filter(
                Q(nombre_proveedor__icontains=q)
                | Q(contacto_proveedor__icontains=q)
                | Q(ciudad__nombre_ciudad__icontains=q)
                | Q(telefono_proveedor__icontains=q)
            )
        if ciudades:
            qs = qs.filter(ciudad__nombre_ciudad__in=ciudades)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['q'] = self.request.GET.get('q', '')
        ctx['ver_bajas'] = self.request.GET.get('ver') == 'bajas'
        ctx['ciudades_sel'] = self.request.GET.getlist('ciudad')
        vigentes = activos(Proveedor)
        ctx['ciudades'] = list(
            vigentes.exclude(ciudad__isnull=True)
            .values_list('ciudad__nombre_ciudad', flat=True)
            .distinct()
            .order_by('ciudad__nombre_ciudad')
        )
        ctx['puede_gestionar'] = _puede_gestionar_catalogo(self.request.user)
        ctx['kpi'] = {
            'total': vigentes.count(),
            'ciudades': len(ctx['ciudades']),
            'ciudades_texto': ', '.join(ctx['ciudades'][:5]),
            'items': items_vigentes().count(),
        }
        ctx['por_ciudad'] = _distribucion_ciudad(vigentes)
        return ctx


class ItemListView(LoginRequiredMixin, ListView):
    model = Item
    template_name = 'catalogos/lista_items.html'
    context_object_name = 'items'
    paginate_by = 6

    def get_queryset(self):
        if self.request.GET.get('ver') == 'bajas':
            qs = Item.objects.exclude(pk__in=items_vigentes().values('pk'))
        else:
            qs = items_vigentes()
        qs = qs.select_related('proveedor', 'categoria', 'modelo__marca', 'unidad').order_by('nombre_item')
        q = self.request.GET.get('q', '').strip()
        categoria = self.request.GET.get('categoria', '').strip()
        if q:
            qs = qs.filter(
                Q(nombre_item__icontains=q)
                | Q(modelo__nombre__icontains=q)
                | Q(modelo__marca__nombre__icontains=q)
                | Q(proveedor__nombre_proveedor__icontains=q)
                | Q(categoria__nombre__icontains=q)
            )
        if categoria.isdigit():
            qs = qs.filter(categoria_id=int(categoria))
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['q'] = self.request.GET.get('q', '')
        ctx['ver_bajas'] = self.request.GET.get('ver') == 'bajas'
        ctx['categoria'] = self.request.GET.get('categoria', '')
        ctx['categorias'] = Categoria.objects.order_by('nombre')
        ctx['puede_gestionar'] = _puede_gestionar_catalogo(self.request.user)
        return ctx


class ProveedorCreateView(CatalogoWriteRequiredMixin, AvisoFormularioMixin, SuccessMessageMixin, CreateView):
    model = Proveedor
    form_class = ProveedorForm
    template_name = 'catalogos/proveedor_form.html'
    success_url = reverse_lazy('lista_proveedores')
    success_message = 'Proveedor guardado exitosamente.'


class ProveedorUpdateView(CatalogoWriteRequiredMixin, AvisoFormularioMixin, SuccessMessageMixin, UpdateView):
    model = Proveedor
    form_class = ProveedorForm
    template_name = 'catalogos/proveedor_form.html'
    success_url = reverse_lazy('lista_proveedores')
    success_message = 'Proveedor actualizado exitosamente.'


class ProveedorDeleteView(CatalogoWriteRequiredMixin, DeleteView):
    model = Proveedor
    template_name = 'catalogos/confirm_delete.html'
    success_url = reverse_lazy('lista_proveedores')

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['objeto_nombre'] = str(self.object)
        ctx['volver_url'] = reverse_lazy('lista_proveedores')
        ctx.update(_contexto_baja('proveedor'))
        return ctx

    def form_valid(self, form):
        dar_de_baja(self.object)
        messages.success(self.request, 'Proveedor dado de baja. El registro se conserva.')
        return HttpResponseRedirect(self.get_success_url())


class ItemCreateView(CatalogoWriteRequiredMixin, AvisoFormularioMixin, SuccessMessageMixin, CreateView):
    model = Item
    form_class = ItemForm
    template_name = 'catalogos/item_form.html'
    success_url = reverse_lazy('lista_items')
    success_message = 'Ítem guardado exitosamente.'


class ItemUpdateView(CatalogoWriteRequiredMixin, AvisoFormularioMixin, SuccessMessageMixin, UpdateView):
    model = Item
    form_class = ItemForm
    template_name = 'catalogos/item_form.html'
    success_url = reverse_lazy('lista_items')
    success_message = 'Ítem actualizado exitosamente.'


class ItemDeleteView(CatalogoWriteRequiredMixin, DeleteView):
    model = Item
    template_name = 'catalogos/confirm_delete.html'
    success_url = reverse_lazy('lista_items')

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['objeto_nombre'] = str(self.object)
        ctx['volver_url'] = reverse_lazy('lista_items')
        ctx.update(_contexto_baja('ítem'))
        return ctx

    def form_valid(self, form):
        dar_de_baja(self.object)
        messages.success(self.request, 'Ítem dado de baja. El registro se conserva.')
        return HttpResponseRedirect(self.get_success_url())


class ActivarProveedorView(CatalogoWriteRequiredMixin, View):
    def post(self, request, pk):
        activar(get_object_or_404(Proveedor, pk=pk))
        messages.success(request, 'Proveedor activado.')
        return redirect('lista_proveedores')


class ActivarItemView(CatalogoWriteRequiredMixin, View):
    def post(self, request, pk):
        item = get_object_or_404(Item, pk=pk)
        activar(item)
        if items_vigentes().filter(pk=item.pk).exists():
            messages.success(request, 'Ítem activado.')
            return redirect('lista_items')
        messages.warning(
            request,
            'El ítem quedó activo, pero su proveedor sigue dado de baja.',
        )
        return redirect(f"{reverse('lista_items')}?ver=bajas")


class CategoriaListView(LoginRequiredMixin, ListView):
    model = Categoria
    template_name = 'catalogos/lista_categorias.html'
    context_object_name = 'categorias'
    ordering = ['nombre']
    paginate_by = 6

    def get_queryset(self):
        qs = super().get_queryset().annotate(items_count=Count('items'))
        q = self.request.GET.get('q', '').strip()
        if q:
            qs = qs.filter(nombre__icontains=q)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['q'] = self.request.GET.get('q', '')
        ctx['puede_gestionar'] = _puede_gestionar_catalogo(self.request.user)
        return ctx


class CategoriaCreateView(CatalogoWriteRequiredMixin, AvisoFormularioMixin, SuccessMessageMixin, CreateView):
    model = Categoria
    form_class = CategoriaForm
    template_name = 'catalogos/categoria_form.html'
    success_url = reverse_lazy('lista_categorias')
    success_message = 'Categoría guardada exitosamente.'


class CategoriaUpdateView(CatalogoWriteRequiredMixin, AvisoFormularioMixin, SuccessMessageMixin, UpdateView):
    model = Categoria
    form_class = CategoriaForm
    template_name = 'catalogos/categoria_form.html'
    success_url = reverse_lazy('lista_categorias')
    success_message = 'Categoría actualizada exitosamente.'


class CategoriaDeleteView(AvisoBorradoProtegidoMixin, CatalogoWriteRequiredMixin, SuccessMessageMixin, DeleteView):
    model = Categoria
    template_name = 'catalogos/confirm_delete.html'
    success_url = reverse_lazy('lista_categorias')
    success_message = 'Categoría eliminada.'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['objeto_nombre'] = str(self.object)
        ctx['volver_url'] = reverse_lazy('lista_categorias')
        return ctx


class CuadrillaListView(LoginRequiredMixin, ListView):
    model = Cuadrilla
    template_name = 'catalogos/lista_cuadrillas.html'
    context_object_name = 'cuadrillas'
    paginate_by = 6
    ordering = ['nombre']

    def get_queryset(self):
        qs = super().get_queryset().select_related('ciudad')
        q = self.request.GET.get('q', '').strip()
        ciudades = [c.strip() for c in self.request.GET.getlist('ciudad') if c.strip()]
        if q:
            qs = qs.filter(
                Q(nombre__icontains=q)
                | Q(especialidad__icontains=q)
                | Q(ciudad__nombre_ciudad__icontains=q)
            )
        if ciudades:
            qs = qs.filter(ciudad__nombre_ciudad__in=ciudades)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['q'] = self.request.GET.get('q', '')
        ctx['ciudades_sel'] = self.request.GET.getlist('ciudad')
        ctx['ciudades'] = list(
            Cuadrilla.objects.exclude(ciudad__isnull=True)
            .values_list('ciudad__nombre_ciudad', flat=True)
            .distinct()
            .order_by('ciudad__nombre_ciudad')
        )
        ctx['puede_gestionar'] = _puede_gestionar_catalogo(self.request.user)
        ctx['kpi'] = {
            'total': Cuadrilla.objects.count(),
            'especialidades': Cuadrilla.objects.exclude(especialidad='').values('especialidad').distinct().count(),
            'ciudades': len(ctx['ciudades']),
            'ciudades_texto': ', '.join(ctx['ciudades'][:5]),
        }
        ctx['por_ciudad'] = _distribucion_ciudad(Cuadrilla.objects.all())
        ctx['por_especialidad'] = _distribucion(Cuadrilla.objects.all(), 'especialidad')
        return ctx


class CuadrillaCreateView(CatalogoWriteRequiredMixin, AvisoFormularioMixin, SuccessMessageMixin, CreateView):
    model = Cuadrilla
    form_class = CuadrillaForm
    template_name = 'catalogos/cuadrilla_form.html'
    success_url = reverse_lazy('lista_cuadrillas')
    success_message = 'Trabajador / cuadrilla guardado exitosamente.'


class CuadrillaUpdateView(CatalogoWriteRequiredMixin, AvisoFormularioMixin, SuccessMessageMixin, UpdateView):
    model = Cuadrilla
    form_class = CuadrillaForm
    template_name = 'catalogos/cuadrilla_form.html'
    success_url = reverse_lazy('lista_cuadrillas')
    success_message = 'Trabajador / cuadrilla actualizado exitosamente.'


class CuadrillaDeleteView(AvisoBorradoProtegidoMixin, CatalogoWriteRequiredMixin, SuccessMessageMixin, DeleteView):
    model = Cuadrilla
    template_name = 'catalogos/confirm_delete.html'
    success_url = reverse_lazy('lista_cuadrillas')
    success_message = 'Trabajador / cuadrilla eliminado.'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['objeto_nombre'] = str(self.object)
        ctx['volver_url'] = reverse_lazy('lista_cuadrillas')
        return ctx


class BodegaListView(LoginRequiredMixin, ListView):
    model = Item
    template_name = 'catalogos/lista_bodega.html'
    context_object_name = 'items'
    paginate_by = 10

    def get_queryset(self):
        qs = items_vigentes().select_related('proveedor', 'categoria', 'modelo__marca', 'unidad').order_by('nombre_item')
        q = self.request.GET.get('q', '').strip()
        if q:
            qs = qs.filter(
                Q(nombre_item__icontains=q)
                | Q(modelo__nombre__icontains=q)
                | Q(modelo__marca__nombre__icontains=q)
                | Q(proveedor__nombre_proveedor__icontains=q)
            )
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['q'] = self.request.GET.get('q', '')
        ctx['puede_gestionar'] = _puede_gestionar_catalogo(self.request.user)
        vigentes = items_vigentes()
        ctx['sin_stock'] = vigentes.filter(stock_item=0).count()
        ctx['con_stock'] = vigentes.filter(stock_item__gt=0).count()
        return ctx


class ActualizarStockView(CatalogoWriteRequiredMixin, View):
    def post(self, request, pk):
        item = get_object_or_404(Item, pk=pk)
        bruto = (request.POST.get('stock') or '').strip()
        destino = request.POST.get('next') or reverse('lista_bodega')
        if not url_has_allowed_host_and_scheme(
            destino,
            allowed_hosts={request.get_host()},
            require_https=request.is_secure(),
        ):
            destino = reverse('lista_bodega')
        if not bruto.isdigit():
            messages.error(request, 'El stock debe ser un número entero, sin letras.')
            return redirect(destino)
        item.stock_item = int(bruto)
        item.save(update_fields=['stock_item'])
        messages.success(request, f'Stock de «{item.nombre_item}» actualizado a {item.stock_item}.')
        return redirect(destino)
