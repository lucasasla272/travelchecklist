# TravelChecklist

Aplicación web para planificar viajes y preparar su checklist de tareas, hecha con Django.

## Funcionalidades
- Registro, login y logout de usuarios.
- Panel personal con saludo, resumen (viajes activos, en curso, próximos y finalizados), progreso global, próximo viaje destacado y tareas con fecha límite.
- CRUD de viajes (título, destino, fechas y notas) con estado deducido de las fechas: **Próximo**, **En curso** o **Finalizado**.
- Listado de viajes con búsqueda, filtro por estado y destino, ordenación y paginación.
- CRUD de tareas por viaje con categoría, prioridad (baja, media, alta) y fecha límite opcional.
- Filtros de tareas por estado, categoría y prioridad, con orden por prioridad, fecha límite o título.
- Marcado rápido de tareas como completadas/pendientes con un clic.
- Indicadores de progreso por viaje y mensajes de confirmación.
- Cada usuario solo puede ver y modificar sus propios viajes y tareas.
- Interfaz responsive (móvil, tablet y escritorio), sin dependencias de frontend externas.

## Tecnologías
- Python 3 y Django 6
- SQLite
- Django Templates, CSS propio (variables, Flexbox y Grid) e iconos SVG en línea
- JavaScript mínimo (menú móvil y cierre de mensajes)

## Instalación y ejecución
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser   # opcional, para acceder a /admin/
python manage.py runserver
```
La aplicación queda disponible en http://127.0.0.1:8000/.

Datos de ejemplo opcionales (requieren un usuario con id 1): `python manage.py loaddata demo_data`.

## Configuración
Los ajustes están en `config/settings.py`. Idioma `es` y zona horaria `Europe/Madrid`.

Copie `.env.example` como referencia y configure estas variables en el entorno del servidor:

```powershell
$env:DJANGO_SECRET_KEY="<clave-aleatoria-larga>"
$env:DJANGO_DEBUG="False"
$env:DJANGO_ALLOWED_HOSTS="example.com,www.example.com"
$env:DJANGO_SECURE_SSL_REDIRECT="True"
$env:DJANGO_SESSION_COOKIE_SECURE="True"
$env:DJANGO_CSRF_COOKIE_SECURE="True"
$env:DJANGO_SECURE_HSTS_SECONDS="31536000"
```

En desarrollo puede seguir usando los valores predeterminados. No active HTTPS, HSTS ni cookies seguras hasta tener TLS configurado.

## Pruebas
```powershell
python manage.py test
```
Cubren autenticación, aislamiento de datos entre usuarios, CRUD de viajes y tareas, estado y progreso, filtros del listado y panel.

## Estructura del proyecto
```
config/                      Configuración del proyecto Django
trips/
  models.py                  Trip y Task (estado y progreso calculados)
  views.py                   Panel, autenticación, viajes y tareas
  forms.py                   TripForm y TaskForm (con validación de fechas)
  urls.py
  tests.py
  static/trips/css/app.css   Estilos y sistema de diseño
  static/trips/js/app.js     Menú móvil y mensajes
  templates/trips/           Páginas
  templates/trips/components/  Componentes reutilizables (iconos, mensajes, campos de formulario, tarjetas, progreso, paginación)
```

## Autor
- Lucas Emiliano Asla Falaschini

## Fecha de creación
2026-10-05