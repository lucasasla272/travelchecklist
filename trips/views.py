from django.contrib import messages
from django.contrib.auth import views as auth_views
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm  # Formulario de registro ya preparado por Django
from django.core.paginator import Paginator  # Divide resultados en páginas
from django.db.models import Count, Q        # Q permite búsquedas OR en varios campos
from django.shortcuts import render, redirect, get_object_or_404           # render devuelve HTML; redirect redirige a otra URL; get_object_or_404 obtiene un objeto o lanza 404 si no existe
from django.utils import timezone
from django.utils.http import urlencode
from django.views.decorators.http import require_POST
from .forms import TripForm, TaskForm
from .models import Trip, Task
# Logica de la visualizacion (las vistas son funciones)
# Create your views here.
TRIPS_PER_PAGE = 6


class LoginView(auth_views.LoginView):
    template_name = 'trips/login.html'

    def form_valid(self, form):
        messages.success(self.request, f'Bienvenido, {form.get_user().username}.')
        return super().form_valid(form)


class LogoutView(auth_views.LogoutView):
    http_method_names = ['post']

    def post(self, request, *args, **kwargs):
        messages.success(request, 'Has cerrado sesión correctamente.')
        return super().post(request, *args, **kwargs)


def home(request):
    # Visitantes: página de bienvenida. Usuarios autenticados: panel personal
    if not request.user.is_authenticated:
        return render(request, 'trips/home.html')

    today = timezone.localdate()
    user_trips = Trip.objects.filter(user=request.user)

    trip_stats = user_trips.aggregate(
        total=Count('id'),
        upcoming=Count('id', filter=Q(start_date__gt=today)),
        ongoing=Count('id', filter=Q(start_date__lte=today, end_date__gte=today)),
        finished=Count('id', filter=Q(end_date__lt=today)),
    )
    task_stats = Task.objects.filter(trip__user=request.user).aggregate(
        total=Count('id'),
        done=Count('id', filter=Q(done=True)),
    )
    task_stats['pending'] = task_stats['total'] - task_stats['done']
    task_stats['progress'] = (
        round(task_stats['done'] * 100 / task_stats['total']) if task_stats['total'] else 0
    )

    active_trips = list(
        user_trips.filter(end_date__gte=today).with_progress().order_by('start_date')[:6]
    )
    finished_trips = list(
        user_trips.filter(end_date__lt=today).with_progress().order_by('-end_date')[:3]
    )
    pending_tasks = list(
        Task.objects
        .filter(trip__user=request.user, done=False, due_date__isnull=False)
        .select_related('trip')
        .order_by('due_date', '-priority')[:5]
    )

    context = {
        'trip_stats': trip_stats,
        'task_stats': task_stats,
        'active_count': trip_stats['upcoming'] + trip_stats['ongoing'],
        'featured_trip': active_trips[0] if active_trips else None,
        'active_trips': active_trips[1:],
        'finished_trips': finished_trips,
        'pending_tasks': pending_tasks,
    }
    return render(request, 'trips/dashboard.html', context)

def signup(request): # (7) cuando un navegador accede a la url de signup de la aplicación trips
    # Si el usuario envía el formulario, procesamos los datos
    if request.method == 'POST':
        form = UserCreationForm(request.POST)

        # Si el formulario es válido, guardamos el nuevo usuario
        if form.is_valid():
            form.save()
            messages.success(request, 'Cuenta creada correctamente. Ya puedes iniciar sesión.')
            return redirect('trips:login')  # Tras registrarse, lo enviamos al login
    else:
        # Si entra por GET, mostramos el formulario vacío
        form = UserCreationForm()

    # Renderizamos el template pasando el formulario al contexto
    return render(request, 'trips/signup.html', {'form': form})

@login_required
def trip_list(request):
    # 1) Consulta base: solo viajes del usuario autenticado
    trips = Trip.objects.filter(user=request.user).with_progress()

    # 2) Leemos parámetros GET del listado
    q = request.GET.get('q', '').strip()
    destination = request.GET.get('destination', '').strip()
    status = request.GET.get('status', '').strip()
    order = request.GET.get('order', 'start_desc')
    if status not in Trip.Status.values:
        status = ''

    # 3) Búsqueda libre en varios campos
    if q:
        trips = trips.filter(
            Q(title__icontains=q) |
            Q(destination__icontains=q) |
            Q(notes__icontains=q)
        )

    # 4) Filtro por destino exacto (lo recibimos desde un desplegable)
    if destination:
        trips = trips.filter(destination=destination)

    # 4b) Filtro por estado (próximo, en curso o finalizado), deducido de las fechas
    if status:
        trips = trips.with_status(status)

    # 5) Orden dinámico según la opción elegida
    order_options = {
        'start_desc': '-start_date',   # Más recientes primero
        'start_asc': 'start_date',     # Más antiguos primero
        'destination_asc': 'destination',
        'created_desc': '-created_at',
        'created_asc': 'created_at',
    }
    trips = trips.order_by(order_options.get(order, '-start_date'))

    # 6) Lista de destinos únicos para rellenar el filtro del template
    destinations = (
        Trip.objects
        .filter(user=request.user)
        .values_list('destination', flat=True)
        .distinct()
        .order_by('destination')
    )

    # 7) Paginación
    paginator = Paginator(trips, TRIPS_PER_PAGE)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    # 8) Enviamos al template tanto la página actual como los filtros activos
    filters = {'q': q, 'destination': destination, 'status': status, 'order': order}
    context = {
        'trips': page_obj.object_list,
        'page_obj': page_obj,
        'q': q,
        'destination': destination,
        'status': status,
        'order': order,
        'destinations': destinations,
        'status_choices': Trip.Status.choices,
        'querystring': urlencode(filters),
        'has_filters': bool(q or destination or status),
    }
    return render(request, 'trips/trip_list.html', context)


@login_required
def trip_create(request):
    # Crear un nuevo viaje
    if request.method == 'POST':
        form = TripForm(request.POST)

        # Si el formulario pasa validación, guardamos el viaje
        if form.is_valid():
            trip = form.save(commit=False)
            trip.user = request.user
            trip.save()
            messages.success(request, f'Viaje «{trip.title}» creado. ¡Añade tus primeras tareas!')
            return redirect('trips:trip_detail', pk=trip.pk)
    else:
        form = TripForm()

    return render(request, 'trips/trip_form.html', {'form': form, 'mode': 'create'})


@login_required
def trip_detail(request, pk):
    # Mostramos el viaje y todas sus tareas asociadas
    trip = get_object_or_404(Trip.objects.with_progress(), pk=pk, user=request.user)
    tasks = trip.tasks.all()

    state = request.GET.get('state', '').strip()
    category = request.GET.get('category', '').strip()
    priority = request.GET.get('priority', '').strip()
    order = request.GET.get('order', 'model').strip()

    if state == 'pending':
        tasks = tasks.filter(done=False)
    elif state == 'done':
        tasks = tasks.filter(done=True)

    if category in Task.Category.values:
        tasks = tasks.filter(category=category)

    if priority in ('1', '2', '3'):
        tasks = tasks.filter(priority=int(priority))

    task_orders = {
        'model': None,
        'priority_desc': '-priority',
        'priority_asc': 'priority',
        'due_asc': 'due_date',
        'due_desc': '-due_date',
        'title_asc': 'title',
    }
    selected_order = task_orders.get(order, None)
    if selected_order:
        tasks = tasks.order_by(selected_order)
    tasks = list(tasks)

    filters = {
        'state': state,
        'category': category,
        'priority': priority,
        'order': order,
    }
    context = {
        'trip': trip,
        'pending_tasks': [task for task in tasks if not task.done],
        'done_tasks': [task for task in tasks if task.done],
        'state': state,
        'category': category,
        'priority': priority,
        'order': order,
        'category_choices': Task.Category.choices,
        'priority_choices': Task.Priority.choices,
        'querystring': urlencode(filters),
        'has_task_filters': bool(state or category or priority or order != 'model'),
        'task_result_count': len(tasks),
    }
    return render(request, 'trips/trip_detail.html', context)


@login_required
def trip_update(request, pk):
    # Editar un viaje existente
    trip = get_object_or_404(Trip, pk=pk, user=request.user)

    if request.method == 'POST':
        form = TripForm(request.POST, instance=trip)
        if form.is_valid():
            form.save()
            messages.success(request, 'Cambios del viaje guardados.')
            return redirect('trips:trip_detail', pk=trip.pk)
    else:
        form = TripForm(instance=trip)

    return render(request, 'trips/trip_form.html', {'form': form, 'mode': 'update', 'trip': trip})


@login_required
def trip_delete(request, pk):
    # Borrar un viaje
    trip = get_object_or_404(Trip, pk=pk, user=request.user)

    if request.method == 'POST':
        title = trip.title
        trip.delete()
        messages.success(request, f'Viaje «{title}» eliminado.')
        return redirect('trips:trip_list')

    return render(request, 'trips/trip_confirm_delete.html', {'trip': trip})


@login_required
def task_create(request, trip_pk):
    # Crear una tarea asociada a un viaje concreto del usuario
    trip = get_object_or_404(Trip, pk=trip_pk, user=request.user)

    if request.method == 'POST':
        form = TaskForm(request.POST)
        if form.is_valid():
            task = form.save(commit=False)
            task.trip = trip
            task.save()
            messages.success(request, 'Tarea añadida.')
            return redirect('trips:trip_detail', pk=trip.pk)
    else:
        form = TaskForm()

    return render(request, 'trips/task_form.html', {'form': form, 'trip': trip, 'mode': 'create'})


@login_required
def task_update(request, pk):
    # Editar una tarea; comprobamos que el usuario sea dueño del viaje al que pertenece
    task = get_object_or_404(Task.objects.select_related('trip'), pk=pk, trip__user=request.user)

    if request.method == 'POST':
        form = TaskForm(request.POST, instance=task)
        if form.is_valid():
            form.save()
            messages.success(request, 'Cambios de la tarea guardados.')
            return redirect('trips:trip_detail', pk=task.trip.pk)
    else:
        form = TaskForm(instance=task)

    return render(request, 'trips/task_form.html', {'form': form, 'trip': task.trip, 'task': task, 'mode': 'update'})


@login_required
@require_POST
def task_toggle(request, pk):
    # Alterna una tarea entre pendiente y completada (solo si es del usuario)
    task = get_object_or_404(Task, pk=pk, trip__user=request.user)
    task.done = not task.done
    task.save(update_fields=['done'])
    return redirect('trips:trip_detail', pk=task.trip_id)


@login_required
def task_delete(request, pk):
    # Borrar tarea y volver al detalle del viaje
    task = get_object_or_404(Task.objects.select_related('trip'), pk=pk, trip__user=request.user)
    trip = task.trip

    if request.method == 'POST':
        task.delete()
        messages.success(request, 'Tarea eliminada.')
        return redirect('trips:trip_detail', pk=trip.pk)

    return render(request, 'trips/task_confirm_delete.html', {'task': task, 'trip': trip})
