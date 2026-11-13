from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Sum
from django.shortcuts import render
from django.utils import timezone

from catalogos.models import Categoria
from cotizaciones.models import Cotizacion, DetalleCotizacion


def _es_admin(user):
    return bool(user.is_superuser or getattr(user, 'rol', '') == 'ADMINISTRADOR')


@login_required
def home_view(request):
    return render(request, 'home.html', {
        'es_admin': _es_admin(request.user),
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

    por_estado = {
        row['estado']: row['total']
        for row in qs.values('estado').annotate(total=Count('id'))
    }

    vendedores_stats = []
    for v in User.objects.filter(
        rol__in=['ASESOR', 'JEFE_VENTAS'],
        is_active=True,
    ).order_by('username'):
        vqs = qs.filter(asesor=v)
        vendedores_stats.append({
            'user': v,
            'nombre': v.get_full_name() or v.username,
            'total': vqs.count(),
            'pendientes': vqs.filter(estado=Cotizacion.Estado.PENDIENTE).count(),
            'aprobadas': vqs.filter(estado=Cotizacion.Estado.APROBADA).count(),
            'adjudicadas': vqs.filter(estado=Cotizacion.Estado.ADJUDICADA).count(),
            'rechazadas': vqs.filter(estado=Cotizacion.Estado.RECHAZADA).count(),
            'monto': sum((c.total for c in vqs), start=0),
        })

    por_categoria = list(
        DetalleCotizacion.objects.filter(
            cotizacion__fecha_creacion__year=anio_int,
            cotizacion__fecha_creacion__month=mes_int,
        )
        .values('item__categoria__nombre')
        .annotate(
            total_items=Count('id'),
            cantidad=Sum('cantidad'),
            monto=Sum('subtotal'),
        )
        .order_by('-monto')
    )

    categorias_catalogo = Categoria.objects.annotate(
        items_count=Count('items'),
    ).order_by('nombre')

    anios_disponibles = list(Cotizacion.objects.dates('fecha_creacion', 'year'))
    anios = sorted({d.year for d in anios_disponibles} | {hoy.year}, reverse=True)

    meses_es = [
        (1, 'Enero'), (2, 'Febrero'), (3, 'Marzo'), (4, 'Abril'),
        (5, 'Mayo'), (6, 'Junio'), (7, 'Julio'), (8, 'Agosto'),
        (9, 'Septiembre'), (10, 'Octubre'), (11, 'Noviembre'), (12, 'Diciembre'),
    ]

    context = {
        'mes': mes_int,
        'anio': anio_int,
        'meses': meses_es,
        'anios': anios,
        'mes_nombre': dict(meses_es).get(mes_int, ''),
        'total_cotizaciones': qs.count(),
        'pendientes': por_estado.get(Cotizacion.Estado.PENDIENTE, 0),
        'aprobadas': por_estado.get(Cotizacion.Estado.APROBADA, 0),
        'rechazadas': por_estado.get(Cotizacion.Estado.RECHAZADA, 0),
        'adjudicadas': por_estado.get(Cotizacion.Estado.ADJUDICADA, 0),
        'monto_mes': sum((c.total for c in qs), start=0),
        'vendedores_stats': vendedores_stats,
        'por_categoria': por_categoria,
        'categorias_catalogo': categorias_catalogo,
        'recientes': qs.order_by('-fecha_creacion')[:8],
        'es_admin': _es_admin(request.user),
    }
    return render(request, 'dashboard.html', context)
