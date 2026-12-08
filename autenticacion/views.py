from decimal import Decimal

from django.contrib import messages
from django.contrib.auth import get_user_model, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.db.models import Count, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from autenticacion.forms import CuentaAdminForm, LoginIdentidadForm, VendedorForm
from autenticacion.models import Rol
from autenticacion.roles import abrir_rol, cerrar_rol, codigo_rol
from catalogos.models import Proveedor
from catalogos.historial import activos, items_vigentes
from cotizaciones.models import IVA_PORCENTAJE, Cotizacion, DetalleCotizacion

MESES_ES = [
    (1, 'Enero'), (2, 'Febrero'), (3, 'Marzo'), (4, 'Abril'),
    (5, 'Mayo'), (6, 'Junio'), (7, 'Julio'), (8, 'Agosto'),
    (9, 'Septiembre'), (10, 'Octubre'), (11, 'Noviembre'), (12, 'Diciembre'),
]


class FrecanvalLoginView(LoginView):
    template_name = 'autenticacion/login.html'
    authentication_form = LoginIdentidadForm

    def form_invalid(self, form):
        messages.error(self.request, 'Usuario o contraseña incorrectos. Intenta de nuevo.')
        return super().form_invalid(form)


def _es_admin(user):
    return bool(user.is_superuser or codigo_rol(user) == 'ADMINISTRADOR')


def _total_con_iva(detalles_qs):
    """Suma subtotales de detalles y agrega IVA (mismo cálculo que Cotizacion.total)."""
    subtotal = detalles_qs.aggregate(s=Sum('subtotal'))['s'] or Decimal('0.00')
    return (subtotal + (subtotal * IVA_PORCENTAJE).quantize(Decimal('0.01'))).quantize(Decimal('0.01'))


def _pct(parte, total):
    if not total:
        return 0
    return round(parte * 100 / total, 1)


def _iniciales(nombre):
    partes = [p for p in nombre.split() if p]
    if not partes:
        return '?'
    if len(partes) == 1:
        return partes[0][:2].upper()
    return (partes[0][0] + partes[1][0]).upper()


@login_required
def home_view(request):
    hoy = timezone.localdate()
    pendientes = Cotizacion.objects.filter(estado_cotizacion=Cotizacion.Estado.PENDIENTE)
    return render(request, 'home.html', {
        'es_admin': _es_admin(request.user),
        'cotizaciones_hoy': Cotizacion.objects.filter(fecha_creacion__date=hoy).count(),
        'total_cotizaciones': Cotizacion.objects.count(),
        'pendientes_count': pendientes.count(),
        'monto_pendiente': _total_con_iva(
            DetalleCotizacion.objects.filter(cotizacion__estado_cotizacion=Cotizacion.Estado.PENDIENTE)
        ),
        'adjudicadas_mes': Cotizacion.objects.filter(
            estado_cotizacion=Cotizacion.Estado.ADJUDICADA,
            fecha_creacion__year=hoy.year,
            fecha_creacion__month=hoy.month,
        ).count(),
        'pdfs_count': Cotizacion.objects.exclude(archivo_pdf='').exclude(archivo_pdf=None).count(),
        'items_count': items_vigentes().count(),
        'proveedores_count': activos(Proveedor).count(),
        'ultima': Cotizacion.objects.order_by('-fecha_creacion').first(),
    })


@login_required
def dashboard_view(request):
    User = get_user_model()
    hoy = timezone.localdate()

    try:
        mes_int = int(request.GET.get('mes', '') or hoy.month)
    except ValueError:
        mes_int = hoy.month
    try:
        anio_int = int(request.GET.get('anio', '') or hoy.year)
    except ValueError:
        anio_int = hoy.year

    if not (1 <= mes_int <= 12):
        mes_int = hoy.month

    qs = Cotizacion.objects.filter(
        fecha_creacion__year=anio_int,
        fecha_creacion__month=mes_int,
    ).select_related('asesor')
    detalles_mes = DetalleCotizacion.objects.filter(
        cotizacion__fecha_creacion__year=anio_int,
        cotizacion__fecha_creacion__month=mes_int,
    )

    mes_ant, anio_ant = (12, anio_int - 1) if mes_int == 1 else (mes_int - 1, anio_int)
    total_mes_anterior = Cotizacion.objects.filter(
        fecha_creacion__year=anio_ant,
        fecha_creacion__month=mes_ant,
    ).count()

    por_estado = {
        row['estado_cotizacion']: row['total']
        for row in qs.values('estado_cotizacion').annotate(total=Count('id'))
    }
    total = qs.count()
    pendientes = por_estado.get(Cotizacion.Estado.PENDIENTE, 0)
    aprobadas = por_estado.get(Cotizacion.Estado.APROBADA, 0)
    adjudicadas = por_estado.get(Cotizacion.Estado.ADJUDICADA, 0)
    rechazadas = por_estado.get(Cotizacion.Estado.RECHAZADA, 0)

    if total_mes_anterior:
        variacion_mes = round((total - total_mes_anterior) * 100 / total_mes_anterior, 1)
    else:
        variacion_mes = None

    vendedores_stats = []
    totales_vendedores = {
        'total': 0, 'pendientes': 0, 'aprobadas': 0,
        'adjudicadas': 0, 'rechazadas': 0, 'monto': Decimal('0.00'),
    }
    for v in User.objects.filter(
        rol__codigo='VENDEDOR',
        is_active=True,
    ).select_related('rol').order_by('username'):
        vqs = qs.filter(asesor=v)
        conteo = {
            row['estado_cotizacion']: row['total']
            for row in vqs.values('estado_cotizacion').annotate(total=Count('id'))
        }
        nombre = v.get_full_name() or v.username
        fila = {
            'user': v,
            'nombre': nombre,
            'iniciales': _iniciales(nombre),
            'rol': v.rol.nombre,
            'total': sum(conteo.values()),
            'pendientes': conteo.get(Cotizacion.Estado.PENDIENTE, 0),
            'aprobadas': conteo.get(Cotizacion.Estado.APROBADA, 0),
            'adjudicadas': conteo.get(Cotizacion.Estado.ADJUDICADA, 0),
            'rechazadas': conteo.get(Cotizacion.Estado.RECHAZADA, 0),
            'monto': _total_con_iva(detalles_mes.filter(cotizacion__asesor=v)),
        }
        for clave in totales_vendedores:
            totales_vendedores[clave] += fila[clave]
        vendedores_stats.append(fila)

    por_categoria = list(
        detalles_mes
        .values('item__categoria__nombre')
        .annotate(
            total_items=Count('id'),
            cantidad=Sum('cantidad'),
            monto=Sum('subtotal'),
        )
        .order_by('-monto')
    )
    monto_categorias = sum((c['monto'] or Decimal('0.00') for c in por_categoria), Decimal('0.00'))
    max_categoria = max((c['monto'] or Decimal('0.00') for c in por_categoria), default=Decimal('0.00'))
    for c in por_categoria:
        monto = c['monto'] or Decimal('0.00')
        c['monto'] = monto
        c['pct'] = _pct(monto, monto_categorias)
        c['ancho'] = max(4, round(monto * 100 / max_categoria)) if max_categoria else 0

    anios_disponibles = list(Cotizacion.objects.dates('fecha_creacion', 'year'))
    anios = sorted({d.year for d in anios_disponibles} | {hoy.year}, reverse=True)

    context = {
        'mes': mes_int,
        'anio': anio_int,
        'meses': MESES_ES,
        'anios': anios,
        'mes_nombre': dict(MESES_ES).get(mes_int, ''),
        'total_cotizaciones': total,
        'variacion_mes': variacion_mes,
        'pendientes': pendientes,
        'aprobadas': aprobadas,
        'rechazadas': rechazadas,
        'adjudicadas': adjudicadas,
        'pct_pendientes': _pct(pendientes, total),
        'pct_aprobadas': _pct(aprobadas, total),
        'pct_rechazadas': _pct(rechazadas, total),
        'monto_adjudicado': _total_con_iva(
            detalles_mes.filter(cotizacion__estado_cotizacion=Cotizacion.Estado.ADJUDICADA)
        ),
        'monto_mes': _total_con_iva(detalles_mes),
        'vendedores_stats': vendedores_stats,
        'totales_vendedores': totales_vendedores,
        'por_categoria': por_categoria,
        'es_admin': _es_admin(request.user),
    }
    return render(request, 'dashboard.html', context)


def _exigir_admin(request):
    if _es_admin(request.user):
        return None
    messages.error(request, 'Solo el administrador puede gestionar usuarios.')
    return redirect('home')


def _cuentas_gestionables(usuario_actual):
    User = get_user_model()
    return (
        User.objects.exclude(pk=usuario_actual.pk)
        .exclude(is_superuser=True)
        .order_by('first_name', 'last_name', 'username')
    )


def _aplicar_vigencia_rol(usuario, rol_anterior_id, activo_anterior):
    if usuario.rol_id != rol_anterior_id:
        abrir_rol(usuario, usuario.rol)
        if not usuario.is_active:
            cerrar_rol(usuario)
        return
    if activo_anterior and not usuario.is_active:
        cerrar_rol(usuario)
    elif (not activo_anterior) and usuario.is_active:
        abrir_rol(usuario, usuario.rol)


@login_required
def lista_usuarios(request):
    bloqueo = _exigir_admin(request)
    if bloqueo:
        return bloqueo
    return render(request, 'autenticacion/usuarios.html', {
        'form': CuentaAdminForm(initial={
            'first_name': request.user.first_name,
            'last_name': request.user.last_name,
        }),
        'vendedores': _cuentas_gestionables(request.user),
    })


@login_required
def guardar_cuenta(request):
    bloqueo = _exigir_admin(request)
    if bloqueo:
        return bloqueo
    if request.method != 'POST':
        return redirect('lista_usuarios')
    form = CuentaAdminForm(request.POST)
    if not form.is_valid():
        messages.error(request, 'No se guardó. Revisa los campos marcados.')
        return render(request, 'autenticacion/usuarios.html', {
            'form': form,
            'vendedores': _cuentas_gestionables(request.user),
        })
    usuario = request.user
    usuario.first_name = form.cleaned_data['first_name'].strip()
    usuario.last_name = form.cleaned_data['last_name'].strip()
    clave = form.cleaned_data.get('password1') or ''
    if clave:
        usuario.set_password(clave)
    usuario.save(update_fields=['first_name', 'last_name', 'password'])
    if clave:
        update_session_auth_hash(request, usuario)
        messages.success(request, 'Tu nombre y tu contraseña quedaron actualizados.')
    else:
        messages.success(request, 'Tu nombre quedó actualizado.')
    return redirect('lista_usuarios')


@login_required
def crear_vendedor(request):
    bloqueo = _exigir_admin(request)
    if bloqueo:
        return bloqueo
    form = VendedorForm(request.POST or None, creando=True)
    if request.method == 'POST' and form.is_valid():
        User = get_user_model()
        vendedor = User(
            username=form.cleaned_data['username'],
            first_name=form.cleaned_data['first_name'].strip(),
            last_name=form.cleaned_data['last_name'].strip(),
            rol=Rol.objects.get(codigo=form.cleaned_data['rol']),
            is_active=form.cleaned_data.get('is_active', False),
            is_staff=False,
            is_superuser=False,
        )
        vendedor.set_password(form.cleaned_data['password1'])
        vendedor.save()
        messages.success(request, f'Se creó el vendedor {vendedor.get_full_name()}.')
        return redirect('lista_usuarios')
    if request.method == 'POST':
        messages.error(request, 'No se guardó. Revisa los campos marcados.')
    return render(request, 'autenticacion/usuario_form.html', {
        'form': form,
        'titulo': 'Nuevo vendedor',
        'subtitulo': 'La cuenta entra con perfil de vendedor',
    })


@login_required
def editar_vendedor(request, pk):
    bloqueo = _exigir_admin(request)
    if bloqueo:
        return bloqueo
    User = get_user_model()
    vendedor = get_object_or_404(
        User.objects.exclude(is_superuser=True).exclude(pk=request.user.pk),
        pk=pk,
    )
    form = VendedorForm(
        request.POST or None,
        creando=False,
        instancia=vendedor,
        initial={
            'username': vendedor.username,
            'first_name': vendedor.first_name,
            'last_name': vendedor.last_name,
            'is_active': vendedor.is_active,
            'rol': vendedor.rol.codigo,
        },
    )
    if request.method == 'POST' and form.is_valid():
        rol_anterior_id = vendedor.rol_id
        activo_anterior = vendedor.is_active
        vendedor.username = form.cleaned_data['username']
        vendedor.first_name = form.cleaned_data['first_name'].strip()
        vendedor.last_name = form.cleaned_data['last_name'].strip()
        vendedor.is_active = form.cleaned_data.get('is_active', False)
        vendedor.rol = Rol.objects.get(codigo=form.cleaned_data['rol'])
        vendedor.is_superuser = False
        clave = form.cleaned_data.get('password1') or ''
        campos = ['username', 'first_name', 'last_name', 'is_active', 'rol', 'is_superuser']
        if clave:
            vendedor.set_password(clave)
            campos.append('password')
        vendedor.save(update_fields=campos)
        _aplicar_vigencia_rol(vendedor, rol_anterior_id, activo_anterior)
        estado = 'activo' if vendedor.is_active else 'inactivo'
        messages.success(request, f'{vendedor.get_full_name()} quedó {estado}.')
        return redirect('lista_usuarios')
    if request.method == 'POST':
        messages.error(request, 'No se guardó. Revisa los campos marcados.')
    return render(request, 'autenticacion/usuario_form.html', {
        'form': form,
        'titulo': 'Editar vendedor',
        'subtitulo': vendedor.username,
    })
