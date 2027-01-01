from django import forms

from apps.customers.models import Customer


class CustomerForm(forms.ModelForm):
    class Meta:
        model = Customer
        fields = ('name', 'email', 'phone')
        labels = {
            'name': 'Nombre',
            'email': 'Email',
            'phone': 'Teléfono',
        }
        widgets = {
            'name': forms.TextInput(
                attrs={
                    'class': (
                        'mt-1 block w-full rounded-lg border border-slate-300 '
                        'px-3 py-2 text-sm shadow-sm focus:border-indigo-500 '
                        'focus:outline-none focus:ring-2 focus:ring-indigo-200'
                    ),
                    'autocomplete': 'organization',
                }
            ),
            'email': forms.EmailInput(
                attrs={
                    'class': (
                        'mt-1 block w-full rounded-lg border border-slate-300 '
                        'px-3 py-2 text-sm shadow-sm focus:border-indigo-500 '
                        'focus:outline-none focus:ring-2 focus:ring-indigo-200'
                    ),
                    'autocomplete': 'email',
                }
            ),
            'phone': forms.TextInput(
                attrs={
                    'class': (
                        'mt-1 block w-full rounded-lg border border-slate-300 '
                        'px-3 py-2 text-sm shadow-sm focus:border-indigo-500 '
                        'focus:outline-none focus:ring-2 focus:ring-indigo-200'
                    ),
                    'autocomplete': 'tel',
                }
            ),
        }
