# modelo: nuestros datos y la relacion con los datos (bases)
from django.conf import settings  # Para referenciar el modelo de usuario activo del proyecto
from django.db import models      # Base para definir modelos Django
from django.db.models import Count, Q
from django.utils import timezone
# ORM DE DJANGO ES MODEL, CADA CLASE HEREDA DE models.Model PARA REPRESENTAR UNA TABLA EN LA BASE DE DATOS


class TripQuerySet(models.QuerySet):
    def with_progress(self):
        # Una sola consulta con el total de tareas y las completadas de cada viaje
        return self.annotate(
            tasks_total=Count('tasks'),
            tasks_done=Count('tasks', filter=Q(tasks__done=True)),
        )

    def with_status(self, status, today=None):
        # El estado se deduce de las fechas; no se guarda en la base de datos
        today = today or timezone.localdate()
        if status == Trip.Status.UPCOMING:
            return self.filter(start_date__gt=today)
        if status == Trip.Status.ONGOING:
            return self.filter(start_date__lte=today, end_date__gte=today)
        if status == Trip.Status.FINISHED:
            return self.filter(end_date__lt=today)
        return self


class Trip(models.Model):
    class Status(models.TextChoices):
        UPCOMING = 'upcoming', 'Próximo'
        ONGOING = 'ongoing', 'En curso'
        FINISHED = 'finished', 'Finalizado'

    # Cada viaje pertenece a un usuario
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,   # Si se borra el usuario, se borran sus viajes
        related_name='trips'        # Permite acceder desde user.trips.all()
    )

    # Campos básicos del viaje
    title = models.CharField(max_length=120)        # Título del viaje
    destination = models.CharField(max_length=120)  # Destino
    start_date = models.DateField()                 # Fecha de inicio
    end_date = models.DateField()                   # Fecha de fin
    notes = models.TextField(blank=True)            # Notas opcionales
    created_at = models.DateTimeField(auto_now_add=True)  # Fecha de creación automática

    objects = TripQuerySet.as_manager()

    class Meta:
        # Orden por defecto al consultar viajes:
        # primero los que empiezan más tarde y, si empatan, los más recientes
        ordering = ['-start_date', '-created_at']

    def __str__(self):
        # Texto legible del objeto, útil en admin y depuración
        return f"{self.title} ({self.destination})"

    @property
    def status(self):
        today = timezone.localdate()
        if self.end_date < today:
            return self.Status.FINISHED
        if self.start_date > today:
            return self.Status.UPCOMING
        return self.Status.ONGOING

    @property
    def status_label(self):
        return self.Status(self.status).label

    @property
    def duration_days(self):
        return (self.end_date - self.start_date).days + 1

    @property
    def days_to_start(self):
        return (self.start_date - timezone.localdate()).days

    @property
    def task_counts(self):
        # Usa las anotaciones de with_progress() si existen; si no, consulta la base de datos
        if hasattr(self, 'tasks_total'):
            return self.tasks_total, self.tasks_done
        data = self.tasks.aggregate(
            total=Count('id'),
            done=Count('id', filter=Q(done=True)),
        )
        return data['total'], data['done']

    @property
    def pending_tasks(self):
        total, done = self.task_counts
        return total - done

    @property
    def progress(self):
        total, done = self.task_counts
        return round(done * 100 / total) if total else 0

class Task(models.Model):
    class Category(models.TextChoices):
        DOCUMENTATION = 'documentation', 'Documentación'
        PACKING = 'packing', 'Equipaje'
        ACCOMMODATION = 'accommodation', 'Alojamiento'
        TRANSPORT = 'transport', 'Transporte'
        HEALTH = 'health', 'Salud'
        ACTIVITIES = 'activities', 'Actividades'
        OTHER = 'other', 'Otros'

    # Opciones cerradas para la prioridad
    class Priority(models.IntegerChoices):
        LOW = 1, 'Baja'
        MEDIUM = 2, 'Media'
        HIGH = 3, 'Alta'

    # Cada tarea pertenece a un viaje ¡¡importante!!
    trip = models.ForeignKey(
        Trip,
        on_delete=models.CASCADE,  # Si se borra el viaje, se borran sus tareas
        related_name='tasks'       # Permite acceder desde trip.tasks.all()
    )

    title = models.CharField(max_length=160)  # Nombre de la tarea

    category = models.CharField(
        max_length=20,
        choices=Category.choices,
        default=Category.OTHER,
        blank=True,
    )

    # Prioridad con valores controlados
    priority = models.IntegerField(
        choices=Priority.choices,
        default=Priority.MEDIUM
    )

    due_date = models.DateField(null=True, blank=True)  # Fecha límite opcional
    done = models.BooleanField(default=False)           # Indica si la tarea está hecha
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        # Primero las pendientes, luego las más prioritarias
        ordering = ['done', '-priority', 'due_date', '-created_at']

    def __str__(self):
        return self.title

    @property
    def is_overdue(self):
        return bool(
            not self.done
            and self.due_date
            and self.due_date < timezone.localdate()
        )