from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.db.models import Q
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, ListView, UpdateView

from autenticacion.permissions import CatalogoWriteRequiredMixin

from .forms import (
    CategoriaForm,
    CuadrillaForm,
    ItemForm,
    OpcionListaForm,
    ProveedorForm,
)
from .models import Categoria, Cuadrilla, Item, OpcionLista, Proveedor


def _puede_gestionar_catalogo(user):
    """Cualquier perfil autenticado del sistema puede gestionar catálogo."""
    if not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    rol = getattr(user, 'rol', '')
    return rol in ('ASESOR', 'ADMINISTRADOR', 'JEFE_VENTAS') or bool(rol)


class ProveedorListView(LoginRequiredMixin, ListView):
    model = Proveedor
    template_name = 'catalogos/lista_proveedores.html'
    context_object_name = 'proveedores'
    paginate_by = 15
    ordering = ['nombre']

    def get_queryset(self):
        qs = super().get_queryset()
        q = self.request.GET.get('q', '').strip()
        if q:
            qs = qs.filter(
                Q(nombre__icontains=q)
                | Q(contacto__icontains=q)
                | Q(ciudad__icontains=q)
                | Q(telefono__icontains=q)
            )
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['q'] = self.request.GET.get('q', '')
        ctx['puede_gestionar'] = _puede_gestionar_catalogo(self.request.user)
        return ctx


class ItemListView(LoginRequiredMixin, ListView):
    model = Item
    template_name = 'catalogos/lista_items.html'
    context_object_name = 'items'
    paginate_by = 15

    def get_queryset(self):
        qs = Item.objects.select_related('proveedor', 'categoria').order_by('nombre')
        q = self.request.GET.get('q', '').strip()
        categoria = self.request.GET.get('categoria', '').strip()
        if q:
            qs = qs.filter(
                Q(nombre__icontains=q)
                | Q(modelo__icontains=q)
                | Q(marca__icontains=q)
                | Q(proveedor__nombre__icontains=q)
            )
        if categoria.isdigit():
            qs = qs.filter(categoria_id=int(categoria))
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['q'] = self.request.GET.get('q', '')
        ctx['categoria'] = self.request.GET.get('categoria', '')
        ctx['categorias'] = Categoria.objects.order_by('nombre')
        ctx['puede_gestionar'] = _puede_gestionar_catalogo(self.request.user)
        return ctx


class ProveedorCreateView(CatalogoWriteRequiredMixin, SuccessMessageMixin, CreateView):
    model = Proveedor
    form_class = ProveedorForm
    template_name = 'catalogos/proveedor_form.html'
    success_url = reverse_lazy('lista_proveedores')
    success_message = 'Proveedor guardado exitosamente.'


class ProveedorUpdateView(CatalogoWriteRequiredMixin, SuccessMessageMixin, UpdateView):
    model = Proveedor
    form_class = ProveedorForm
    template_name = 'catalogos/proveedor_form.html'
    success_url = reverse_lazy('lista_proveedores')
    success_message = 'Proveedor actualizado exitosamente.'


class ProveedorDeleteView(CatalogoWriteRequiredMixin, SuccessMessageMixin, DeleteView):
    model = Proveedor
    template_name = 'catalogos/confirm_delete.html'
    success_url = reverse_lazy('lista_proveedores')
    success_message = 'Proveedor eliminado.'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['objeto_nombre'] = str(self.object)
        ctx['volver_url'] = reverse_lazy('lista_proveedores')
        return ctx


class ItemCreateView(CatalogoWriteRequiredMixin, SuccessMessageMixin, CreateView):
    model = Item
    form_class = ItemForm
    template_name = 'catalogos/item_form.html'
    success_url = reverse_lazy('lista_items')
    success_message = 'Ítem guardado exitosamente.'


class ItemUpdateView(CatalogoWriteRequiredMixin, SuccessMessageMixin, UpdateView):
    model = Item
    form_class = ItemForm
    template_name = 'catalogos/item_form.html'
    success_url = reverse_lazy('lista_items')
    success_message = 'Ítem actualizado exitosamente.'


class ItemDeleteView(CatalogoWriteRequiredMixin, SuccessMessageMixin, DeleteView):
    model = Item
    template_name = 'catalogos/confirm_delete.html'
    success_url = reverse_lazy('lista_items')
    success_message = 'Ítem eliminado.'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['objeto_nombre'] = str(self.object)
        ctx['volver_url'] = reverse_lazy('lista_items')
        return ctx


class CategoriaListView(LoginRequiredMixin, ListView):
    model = Categoria
    template_name = 'catalogos/lista_categorias.html'
    context_object_name = 'categorias'
    ordering = ['nombre']
    paginate_by = 20

    def get_queryset(self):
        qs = super().get_queryset()
        q = self.request.GET.get('q', '').strip()
        if q:
            qs = qs.filter(nombre__icontains=q)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['q'] = self.request.GET.get('q', '')
        ctx['puede_gestionar'] = _puede_gestionar_catalogo(self.request.user)
        return ctx


class CategoriaCreateView(CatalogoWriteRequiredMixin, SuccessMessageMixin, CreateView):
    model = Categoria
    form_class = CategoriaForm
    template_name = 'catalogos/categoria_form.html'
    success_url = reverse_lazy('lista_categorias')
    success_message = 'Categoría guardada exitosamente.'


class CategoriaUpdateView(CatalogoWriteRequiredMixin, SuccessMessageMixin, UpdateView):
    model = Categoria
    form_class = CategoriaForm
    template_name = 'catalogos/categoria_form.html'
    success_url = reverse_lazy('lista_categorias')
    success_message = 'Categoría actualizada exitosamente.'


class CategoriaDeleteView(CatalogoWriteRequiredMixin, SuccessMessageMixin, DeleteView):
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
    paginate_by = 15
    ordering = ['nombre']

    def get_queryset(self):
        qs = super().get_queryset()
        q = self.request.GET.get('q', '').strip()
        if q:
            qs = qs.filter(
                Q(nombre__icontains=q)
                | Q(especialidad__icontains=q)
                | Q(ciudad__icontains=q)
            )
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['q'] = self.request.GET.get('q', '')
        ctx['puede_gestionar'] = _puede_gestionar_catalogo(self.request.user)
        return ctx


class CuadrillaCreateView(CatalogoWriteRequiredMixin, SuccessMessageMixin, CreateView):
    model = Cuadrilla
    form_class = CuadrillaForm
    template_name = 'catalogos/cuadrilla_form.html'
    success_url = reverse_lazy('lista_cuadrillas')
    success_message = 'Instalación / cuadrilla guardada exitosamente.'


class CuadrillaUpdateView(CatalogoWriteRequiredMixin, SuccessMessageMixin, UpdateView):
    model = Cuadrilla
    form_class = CuadrillaForm
    template_name = 'catalogos/cuadrilla_form.html'
    success_url = reverse_lazy('lista_cuadrillas')
    success_message = 'Instalación / cuadrilla actualizada exitosamente.'


class CuadrillaDeleteView(CatalogoWriteRequiredMixin, SuccessMessageMixin, DeleteView):
    model = Cuadrilla
    template_name = 'catalogos/confirm_delete.html'
    success_url = reverse_lazy('lista_cuadrillas')
    success_message = 'Instalación / cuadrilla eliminada.'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['objeto_nombre'] = str(self.object)
        ctx['volver_url'] = reverse_lazy('lista_cuadrillas')
        return ctx


class OpcionListaListView(LoginRequiredMixin, ListView):
    model = OpcionLista
    template_name = 'catalogos/lista_opciones.html'
    context_object_name = 'opciones'
    ordering = ['tipo', 'valor']
    paginate_by = 20

    def get_queryset(self):
        qs = super().get_queryset()
        q = self.request.GET.get('q', '').strip()
        if q:
            qs = qs.filter(valor__icontains=q)
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['q'] = self.request.GET.get('q', '')
        context['puede_gestionar'] = _puede_gestionar_catalogo(self.request.user)
        return context


class OpcionListaCreateView(CatalogoWriteRequiredMixin, SuccessMessageMixin, CreateView):
    model = OpcionLista
    form_class = OpcionListaForm
    template_name = 'catalogos/opcion_lista_form.html'
    success_url = reverse_lazy('lista_opciones')
    success_message = 'Opción de lista guardada exitosamente.'


class OpcionListaUpdateView(CatalogoWriteRequiredMixin, SuccessMessageMixin, UpdateView):
    model = OpcionLista
    form_class = OpcionListaForm
    template_name = 'catalogos/opcion_lista_form.html'
    success_url = reverse_lazy('lista_opciones')
    success_message = 'Opción de lista actualizada.'


class OpcionListaDeleteView(CatalogoWriteRequiredMixin, SuccessMessageMixin, DeleteView):
    model = OpcionLista
    template_name = 'catalogos/confirm_delete.html'
    success_url = reverse_lazy('lista_opciones')
    success_message = 'Opción eliminada.'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['objeto_nombre'] = str(self.object)
        ctx['volver_url'] = reverse_lazy('lista_opciones')
        return ctx
