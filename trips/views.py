from django.contrib.auth.forms import UserCreationForm  # Formulario de registro ya preparado por Django
from django.shortcuts import render, redirect           # render devuelve HTML; redirect redirige a otra URL
# Logica de la visualizacion (las vistas son funciones)
# Create your views here.
def home(request): # (4) cuando un navegador accede a la url de la home de la aplicación trips
    return render(request, 'trips/home.html') # Renderiza (muestra) la plantilla home.html de la aplicación trips

def signup(request): # (7) cuando un navegador accede a la url de signup de la aplicación trips
    # Si el usuario envía el formulario, procesamos los datos
    if request.method == 'POST':
        form = UserCreationForm(request.POST)

        # Si el formulario es válido, guardamos el nuevo usuario
        if form.is_valid():
            form.save()
            return redirect('trips:login')  # Tras registrarse, lo enviamos al login
    else:
        # Si entra por GET, mostramos el formulario vacío
        form = UserCreationForm()

    # Renderizamos el template pasando el formulario al contexto
    return render(request, 'trips/signup.html', {'form': form})