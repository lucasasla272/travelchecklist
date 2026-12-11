from django import forms
from .models import Trip, Task


class TripForm(forms.ModelForm):
    class Meta:
        model = Trip
        fields = ['title', 'destination', 'start_date', 'end_date', 'notes']
        labels = {
            'title': 'Nombre del viaje',
            'destination': 'Destino',
            'start_date': 'Fecha de inicio',
            'end_date': 'Fecha de fin',
            'notes': 'Notas',
        }
        widgets = {
            'title': forms.TextInput(attrs={'placeholder': 'Ej. Escapada a Lisboa'}),
            'destination': forms.TextInput(attrs={'placeholder': 'Ej. Lisboa, Portugal'}),
            'start_date': forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'}),
            'end_date': forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'}),
            'notes': forms.Textarea(attrs={'rows': 4, 'placeholder': 'Ideas, reservas, contactos…'}),
        }

    def clean(self):
        cleaned_data = super().clean()
        start_date = cleaned_data.get('start_date')
        end_date = cleaned_data.get('end_date')
        if start_date and end_date and end_date < start_date:
            self.add_error('end_date', 'La fecha de fin no puede ser anterior a la de inicio.')
        return cleaned_data


class TaskForm(forms.ModelForm):
    class Meta:
        model = Task
        fields = ['title', 'category', 'priority', 'due_date', 'done']
        labels = {
            'title': 'Tarea',
            'category': 'Categoría',
            'priority': 'Prioridad',
            'due_date': 'Fecha límite',
            'done': 'Ya está completada',
        }
        widgets = {
            'title': forms.TextInput(attrs={'placeholder': 'Ej. Reservar hotel'}),
            'due_date': forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'}),
        }