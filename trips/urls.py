from django.urls import path # funcion para definir rutas
from . import views # (2)

app_name = 'trips' # Este nombre debe coincidir con el nombre de la aplicacion (en este caso del modulo trips)

urlpatterns = [
    path('', views.home, name='home'),  # Aquí se definirán las rutas de la aplicación trips
] # como es la home '' va vacio, views.home se va a encargar de lo que pase cuando se llega a la raiz