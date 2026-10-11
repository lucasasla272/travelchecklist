from django.contrib.auth import views as auth_views  # Vistas genéricas de autenticación
from django.urls import path
from . import views # (2)

app_name = 'trips' # Este nombre debe coincidir con el nombre de la aplicacion (en este caso del modulo trips)

urlpatterns = [
    path('', views.home, name='home'),  # Aquí se definirán las rutas de la aplicación trips
# como es la home '' va vacio, views.home se va a encargar de lo que pase cuando se llega a la raiz
    path('signup/', views.signup, name='signup'),  # Ruta para la página de registro de usuarios

# Login usando la vista generica de Django y nuestro template personalizado (de Django "auth_views...")
    path('login/', auth_views.LoginView.as_view(template_name='trips/login.html'), name='login'),  # Ruta para la página de inicio de sesión de usuarios
# Logout usando la vista generica de Django y nuestro template personalizado
    path('logout/', auth_views.LogoutView.as_view(), name='logout'), # Ruta para cerrar sesión de usuarios
] 