from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .forms import TripForm
from .models import Task, Trip

User = get_user_model()


def make_trip(user, title='Viaje', start_offset=10, length=3, **kwargs):
    today = timezone.localdate()
    start = today + timedelta(days=start_offset)
    return Trip.objects.create(
        user=user,
        title=title,
        destination=kwargs.pop('destination', 'Lisboa'),
        start_date=start,
        end_date=start + timedelta(days=length),
        **kwargs,
    )


class BaseTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.alice = User.objects.create_user('alice', password='pass-segura-123')
        cls.bob = User.objects.create_user('bob', password='pass-segura-123')


class AuthTests(BaseTestCase):
    def test_signup_creates_user_and_redirects_to_login(self):
        response = self.client.post(reverse('trips:signup'), {
            'username': 'carla',
            'password1': 'clave-muy-segura-9',
            'password2': 'clave-muy-segura-9',
        })
        self.assertRedirects(response, reverse('trips:login'))
        self.assertTrue(User.objects.filter(username='carla').exists())

    def test_signup_shows_errors_on_invalid_data(self):
        response = self.client.post(reverse('trips:signup'), {
            'username': 'carla', 'password1': 'abc', 'password2': 'xyz',
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'field-error')
        self.assertFalse(User.objects.filter(username='carla').exists())

    def test_login_and_logout(self):
        response = self.client.post(reverse('trips:login'), {
            'username': 'alice', 'password': 'pass-segura-123',
        })
        self.assertRedirects(response, reverse('trips:home'))
        response = self.client.post(reverse('trips:logout'), follow=True)
        self.assertRedirects(response, reverse('trips:home'))
        self.assertNotIn('_auth_user_id', self.client.session)
        self.assertContains(response, 'Has cerrado sesión correctamente')

    def test_logout_requires_post(self):
        self.client.force_login(self.alice)
        response = self.client.get(reverse('trips:logout'))
        self.assertEqual(response.status_code, 405)
        self.assertIn('_auth_user_id', self.client.session)

    def test_login_wrong_password_shows_error(self):
        response = self.client.post(reverse('trips:login'), {
            'username': 'alice', 'password': 'incorrecta',
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'alert-error')

    def test_login_page_does_not_leak_template_comments(self):
        response = self.client.get(reverse('trips:login'))
        self.assertNotContains(response, '# (9)')

    def test_protected_views_redirect_anonymous_users(self):
        trip = make_trip(self.alice)
        task = Task.objects.create(trip=trip, title='Tarea')
        urls = [
            reverse('trips:trip_list'),
            reverse('trips:trip_create'),
            reverse('trips:trip_detail', args=[trip.pk]),
            reverse('trips:trip_update', args=[trip.pk]),
            reverse('trips:trip_delete', args=[trip.pk]),
            reverse('trips:task_create', args=[trip.pk]),
            reverse('trips:task_update', args=[task.pk]),
            reverse('trips:task_delete', args=[task.pk]),
        ]
        for url in urls:
            response = self.client.get(url)
            self.assertEqual(response.status_code, 302, url)
            self.assertTrue(response.url.startswith(reverse('trips:login')), url)
        response = self.client.post(reverse('trips:task_toggle', args=[task.pk]))
        self.assertEqual(response.status_code, 302)
        task.refresh_from_db()
        self.assertFalse(task.done)


class OwnershipTests(BaseTestCase):
    def setUp(self):
        self.trip = make_trip(self.alice, title='De Alice')
        self.task = Task.objects.create(trip=self.trip, title='Tarea de Alice')
        self.client.force_login(self.bob)

    def test_list_only_shows_own_trips(self):
        make_trip(self.bob, title='De Bob')
        response = self.client.get(reverse('trips:trip_list'))
        self.assertContains(response, 'De Bob')
        self.assertNotContains(response, 'De Alice')

    def test_dashboard_only_counts_own_data(self):
        response = self.client.get(reverse('trips:home'))
        self.assertEqual(response.context['trip_stats']['total'], 0)
        self.assertEqual(response.context['task_stats']['total'], 0)
        self.assertNotContains(response, 'De Alice')

    def test_other_users_trip_returns_404(self):
        for name in ('trip_detail', 'trip_update', 'trip_delete'):
            response = self.client.get(reverse(f'trips:{name}', args=[self.trip.pk]))
            self.assertEqual(response.status_code, 404, name)
        self.assertEqual(self.client.get(reverse('trips:task_create', args=[self.trip.pk])).status_code, 404)

    def test_other_users_task_returns_404(self):
        for name in ('task_update', 'task_delete'):
            response = self.client.get(reverse(f'trips:{name}', args=[self.task.pk]))
            self.assertEqual(response.status_code, 404, name)

    def test_cannot_modify_or_delete_other_users_data(self):
        self.client.post(reverse('trips:trip_update', args=[self.trip.pk]), {
            'title': 'Hackeado', 'destination': 'X',
            'start_date': '2030-01-01', 'end_date': '2030-01-02',
        })
        self.client.post(reverse('trips:task_toggle', args=[self.task.pk]))
        self.client.post(reverse('trips:task_delete', args=[self.task.pk]))
        self.client.post(reverse('trips:trip_delete', args=[self.trip.pk]))
        self.trip.refresh_from_db()
        self.task.refresh_from_db()
        self.assertEqual(self.trip.title, 'De Alice')
        self.assertFalse(self.task.done)

    def test_cannot_create_task_in_other_users_trip(self):
        response = self.client.post(reverse('trips:task_create', args=[self.trip.pk]), {
            'title': 'Intrusa', 'priority': 2,
        })
        self.assertEqual(response.status_code, 404)
        self.assertFalse(Task.objects.filter(title='Intrusa').exists())


class TripCrudTests(BaseTestCase):
    def setUp(self):
        self.client.force_login(self.alice)

    def test_create_trip_assigns_current_user(self):
        response = self.client.post(reverse('trips:trip_create'), {
            'title': 'Roma', 'destination': 'Roma',
            'start_date': '2030-05-01', 'end_date': '2030-05-05', 'notes': '',
        })
        trip = Trip.objects.get(title='Roma')
        self.assertRedirects(response, reverse('trips:trip_detail', args=[trip.pk]))
        self.assertEqual(trip.user, self.alice)

    def test_create_trip_shows_success_message(self):
        response = self.client.post(reverse('trips:trip_create'), {
            'title': 'Roma', 'destination': 'Roma',
            'start_date': '2030-05-01', 'end_date': '2030-05-05',
        }, follow=True)
        self.assertContains(response, 'alert-success')

    def test_end_date_before_start_date_is_rejected(self):
        response = self.client.post(reverse('trips:trip_create'), {
            'title': 'Roma', 'destination': 'Roma',
            'start_date': '2030-05-10', 'end_date': '2030-05-05',
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'no puede ser anterior')
        self.assertFalse(Trip.objects.exists())

    def test_form_accepts_same_day_trip(self):
        form = TripForm({
            'title': 'Día', 'destination': 'X',
            'start_date': '2030-05-05', 'end_date': '2030-05-05',
        })
        self.assertTrue(form.is_valid())

    def test_edit_forms_render_dates_in_iso_format_for_date_inputs(self):
        trip = make_trip(self.alice)
        task = Task.objects.create(trip=trip, title='T', due_date=trip.start_date)
        response = self.client.get(reverse('trips:trip_update', args=[trip.pk]))
        self.assertContains(response, f'value="{trip.start_date.isoformat()}"')
        response = self.client.get(reverse('trips:task_update', args=[task.pk]))
        self.assertContains(response, f'value="{task.due_date.isoformat()}"')

    def test_update_trip(self):
        trip = make_trip(self.alice)
        response = self.client.post(reverse('trips:trip_update', args=[trip.pk]), {
            'title': 'Nuevo título', 'destination': 'Oporto',
            'start_date': '2030-06-01', 'end_date': '2030-06-03', 'notes': 'Notas',
        })
        self.assertRedirects(response, reverse('trips:trip_detail', args=[trip.pk]))
        trip.refresh_from_db()
        self.assertEqual((trip.title, trip.destination), ('Nuevo título', 'Oporto'))

    def test_delete_trip_requires_post_and_removes_tasks(self):
        trip = make_trip(self.alice)
        Task.objects.create(trip=trip, title='T')
        self.assertEqual(self.client.get(reverse('trips:trip_delete', args=[trip.pk])).status_code, 200)
        self.assertTrue(Trip.objects.filter(pk=trip.pk).exists())
        response = self.client.post(reverse('trips:trip_delete', args=[trip.pk]))
        self.assertRedirects(response, reverse('trips:trip_list'))
        self.assertFalse(Trip.objects.filter(pk=trip.pk).exists())
        self.assertFalse(Task.objects.exists())


class TaskCrudTests(BaseTestCase):
    def setUp(self):
        self.client.force_login(self.alice)
        self.trip = make_trip(self.alice)

    def test_create_update_delete_task(self):
        response = self.client.post(reverse('trips:task_create', args=[self.trip.pk]), {
            'title': 'Reservar hotel', 'priority': 3, 'due_date': '2030-01-01',
        })
        self.assertRedirects(response, reverse('trips:trip_detail', args=[self.trip.pk]))
        task = Task.objects.get(title='Reservar hotel')
        self.assertEqual(task.trip, self.trip)
        self.assertFalse(task.done)

        self.client.post(reverse('trips:task_update', args=[task.pk]), {
            'title': 'Reservar hostal', 'priority': 1, 'done': 'on',
        })
        task.refresh_from_db()
        self.assertEqual((task.title, task.priority, task.done), ('Reservar hostal', 1, True))

        self.client.post(reverse('trips:task_delete', args=[task.pk]))
        self.assertFalse(Task.objects.exists())

    def test_toggle_task_flips_done_and_requires_post(self):
        task = Task.objects.create(trip=self.trip, title='T')
        self.assertEqual(self.client.get(reverse('trips:task_toggle', args=[task.pk])).status_code, 405)
        self.client.post(reverse('trips:task_toggle', args=[task.pk]))
        task.refresh_from_db()
        self.assertTrue(task.done)
        self.client.post(reverse('trips:task_toggle', args=[task.pk]))
        task.refresh_from_db()
        self.assertFalse(task.done)

    def test_task_title_is_required(self):
        response = self.client.post(reverse('trips:task_create', args=[self.trip.pk]), {'title': '', 'priority': 2})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'field-error')

    def test_category_is_saved_and_defaults_to_other(self):
        response = self.client.post(reverse('trips:task_create', args=[self.trip.pk]), {
            'title': 'Reservar hotel',
            'category': 'accommodation',
            'priority': 2,
        })
        self.assertRedirects(response, reverse('trips:trip_detail', args=[self.trip.pk]))
        task = Task.objects.get(title='Reservar hotel')
        self.assertEqual(task.category, Task.Category.ACCOMMODATION)

        default_task = Task.objects.create(trip=self.trip, title='Sin categoría')
        self.assertEqual(default_task.category, Task.Category.OTHER)

    def test_detail_filters_tasks_by_state_category_and_priority(self):
        Task.objects.create(trip=self.trip, title='Pendiente transporte', category='transport', priority=3)
        Task.objects.create(trip=self.trip, title='Hecha salud', category='health', priority=1, done=True)
        Task.objects.create(trip=self.trip, title='Pendiente salud', category='health', priority=2)

        response = self.client.get(
            reverse('trips:trip_detail', args=[self.trip.pk]),
            {'state': 'pending', 'category': 'health', 'priority': '2'},
        )
        self.assertContains(response, 'Pendiente salud')
        self.assertNotContains(response, 'Hecha salud')
        self.assertNotContains(response, 'Pendiente transporte')
        self.assertTrue(response.context['has_task_filters'])
        self.assertEqual(response.context['task_result_count'], 1)

    def test_detail_filters_no_matches_has_empty_state(self):
        Task.objects.create(trip=self.trip, title='Una tarea', category='transport')
        response = self.client.get(
            reverse('trips:trip_detail', args=[self.trip.pk]),
            {'category': 'health'},
        )
        self.assertContains(response, 'Ninguna tarea coincide con los filtros')

    def test_detail_orders_tasks_by_priority(self):
        Task.objects.create(trip=self.trip, title='Alta', category='transport', priority=3)
        Task.objects.create(trip=self.trip, title='Baja', category='packing', priority=1)
        response = self.client.get(
            reverse('trips:trip_detail', args=[self.trip.pk]),
            {'order': 'priority_asc'},
        )
        tasks = response.context['pending_tasks']
        self.assertEqual([task.title for task in tasks], ['Baja', 'Alta'])


class TripModelTests(BaseTestCase):
    def test_status_is_derived_from_dates(self):
        self.assertEqual(make_trip(self.alice, start_offset=5).status, Trip.Status.UPCOMING)
        self.assertEqual(make_trip(self.alice, start_offset=-1, length=3).status, Trip.Status.ONGOING)
        self.assertEqual(make_trip(self.alice, start_offset=0, length=0).status, Trip.Status.ONGOING)
        self.assertEqual(make_trip(self.alice, start_offset=-10, length=2).status, Trip.Status.FINISHED)

    def test_progress_with_and_without_annotations(self):
        trip = make_trip(self.alice)
        self.assertEqual(trip.progress, 0)
        Task.objects.create(trip=trip, title='A', done=True)
        Task.objects.create(trip=trip, title='B')
        Task.objects.create(trip=trip, title='C')
        Task.objects.create(trip=trip, title='D', done=True)
        self.assertEqual(trip.progress, 50)
        annotated = Trip.objects.with_progress().get(pk=trip.pk)
        self.assertEqual((annotated.progress, annotated.pending_tasks), (50, 2))

    def test_annotated_progress_uses_a_single_query(self):
        for index in range(3):
            trip = make_trip(self.alice, title=f'T{index}')
            Task.objects.create(trip=trip, title='x', done=True)
        with self.assertNumQueries(1):
            progress = [trip.progress for trip in Trip.objects.with_progress()]
        self.assertEqual(progress, [100, 100, 100])

    def test_overdue_task(self):
        trip = make_trip(self.alice)
        yesterday = timezone.localdate() - timedelta(days=1)
        self.assertTrue(Task.objects.create(trip=trip, title='a', due_date=yesterday).is_overdue)
        self.assertFalse(Task.objects.create(trip=trip, title='b', due_date=yesterday, done=True).is_overdue)
        self.assertFalse(Task.objects.create(trip=trip, title='c').is_overdue)


class ListAndDashboardTests(BaseTestCase):
    def setUp(self):
        self.client.force_login(self.alice)

    def test_dashboard_empty_state(self):
        response = self.client.get(reverse('trips:home'))
        self.assertContains(response, 'Aún no tienes ningún viaje')

    def test_dashboard_stats(self):
        upcoming = make_trip(self.alice, title='Próximo', start_offset=5)
        make_trip(self.alice, title='Curso', start_offset=-1)
        make_trip(self.alice, title='Pasado', start_offset=-20)
        Task.objects.create(trip=upcoming, title='a', done=True)
        Task.objects.create(trip=upcoming, title='b')
        response = self.client.get(reverse('trips:home'))
        stats = response.context['trip_stats']
        self.assertEqual((stats['total'], stats['upcoming'], stats['ongoing'], stats['finished']), (3, 1, 1, 1))
        self.assertEqual(response.context['active_count'], 2)
        self.assertEqual(response.context['task_stats']['progress'], 50)
        self.assertEqual(response.context['featured_trip'].title, 'Curso')

    def test_anonymous_home_is_landing(self):
        self.client.logout()
        response = self.client.get(reverse('trips:home'))
        self.assertContains(response, 'Crear cuenta')

    def test_status_filter_search_and_invalid_status(self):
        make_trip(self.alice, title='Próximo', start_offset=5)
        make_trip(self.alice, title='Pasado', start_offset=-20, destination='Roma')
        response = self.client.get(reverse('trips:trip_list'), {'status': 'finished'})
        self.assertEqual([t.title for t in response.context['trips']], ['Pasado'])
        response = self.client.get(reverse('trips:trip_list'), {'q': 'roma'})
        self.assertEqual([t.title for t in response.context['trips']], ['Pasado'])
        response = self.client.get(reverse('trips:trip_list'), {'status': 'inventado'})
        self.assertEqual(len(response.context['trips']), 2)

    def test_pagination_keeps_filters(self):
        for index in range(8):
            make_trip(self.alice, title=f'Viaje {index}', start_offset=index + 1)
        response = self.client.get(reverse('trips:trip_list'), {'status': 'upcoming'})
        self.assertEqual(len(response.context['trips']), 6)
        self.assertContains(response, 'status=upcoming&amp;order=start_desc&amp;page=2')
        response = self.client.get(reverse('trips:trip_list'), {'status': 'upcoming', 'page': 2})
        self.assertEqual(len(response.context['trips']), 2)

    def test_trip_detail_groups_tasks(self):
        trip = make_trip(self.alice)
        Task.objects.create(trip=trip, title='Pendiente uno')
        Task.objects.create(trip=trip, title='Hecha uno', done=True)
        response = self.client.get(reverse('trips:trip_detail', args=[trip.pk]))
        self.assertEqual([t.title for t in response.context['pending_tasks']], ['Pendiente uno'])
        self.assertEqual([t.title for t in response.context['done_tasks']], ['Hecha uno'])
