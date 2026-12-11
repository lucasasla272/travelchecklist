# Funcionalidades que yo quiero hacer en la pagina, tanto el admin como el usuario final
# Aquí se registrarán los modelos para que sean visibles y gestionables desde el panel de administración de Django.
# Register your models here.
from django.contrib import admin
from .models import Task, Trip


@admin.register(Trip) # Registro del modelo Trip en el admin de Django
class TripAdmin(admin.ModelAdmin):
    # Columnas visibles en la lista del admin
    list_display = ('id', 'title', 'destination', 'start_date', 'end_date', 'user')

    # Campos sobre los que se puede buscar desde la caja de búsqueda
    search_fields = ('title', 'destination', 'notes', 'user__username')

    # Filtros laterales
    list_filter = ('destination', 'start_date')


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ('title', 'trip', 'category', 'priority', 'due_date', 'done')
    list_filter = ('category', 'priority', 'done')
    search_fields = ('title', 'trip__title', 'trip__destination')