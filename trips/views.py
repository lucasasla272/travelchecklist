from django.shortcuts import render
# Logica de la visualizacion (las vistas son funciones)
# Create your views here.
def home(request): # (4) cuando un navegador accede a la url de la home de la aplicación trips
    return render(request, 'trips/home.html') # Renderiza (muestra) la plantilla home.html de la aplicación trips