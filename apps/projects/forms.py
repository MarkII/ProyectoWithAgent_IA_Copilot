from django import forms

from apps.customers.models import Customer
from apps.projects.models import Project


class ProjectForm(forms.ModelForm):
    customer = forms.ModelChoiceField(
        queryset=Customer.objects.order_by('name', 'pk'),
        label='Cliente',
    )

    class Meta:
        model = Project
        fields = ('name', 'description', 'customer')
        labels = {
            'name': 'Nombre del proyecto',
            'description': 'Descripción',
        }
        widgets = {
            'name': forms.TextInput(
                attrs={
                    'class': (
                        'mt-1 block w-full rounded-lg border border-slate-300 '
                        'px-3 py-2 text-sm shadow-sm focus:border-indigo-500 '
                        'focus:outline-none focus:ring-2 focus:ring-indigo-200'
                    ),
                    'autocomplete': 'off',
                }
            ),
            'description': forms.Textarea(
                attrs={
                    'class': (
                        'mt-1 block w-full rounded-lg border border-slate-300 '
                        'px-3 py-2 text-sm shadow-sm focus:border-indigo-500 '
                        'focus:outline-none focus:ring-2 focus:ring-indigo-200'
                    ),
                    'rows': 4,
                }
            ),
            'customer': forms.Select(
                attrs={
                    'class': (
                        'mt-1 block w-full rounded-lg border border-slate-300 '
                        'bg-white px-3 py-2 text-sm shadow-sm focus:border-indigo-500 '
                        'focus:outline-none focus:ring-2 focus:ring-indigo-200'
                    ),
                }
            ),
        }
