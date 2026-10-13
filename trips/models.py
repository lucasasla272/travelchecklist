# modelo: nuestros datos y la relacion con los datos (bases)
from django.conf import settings  # Para referenciar el modelo de usuario activo del proyecto
from django.db import models      # Base para definir modelos Django
# ORM DE DJANGO ES MODEL, CADA CLASE HEREDA DE models.Model PARA REPRESENTAR UNA TABLA EN LA BASE DE DATOS

class Trip(models.Model):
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

    class Meta:
        # Orden por defecto al consultar viajes:
        # primero los que empiezan más tarde y, si empatan, los más recientes
        ordering = ['-start_date', '-created_at']

    def __str__(self):
        # Texto legible del objeto, útil en admin y depuración
        return f"{self.title} ({self.destination})"

class Task(models.Model):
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