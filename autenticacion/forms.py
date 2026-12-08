from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.password_validation import validate_password

from autenticacion.identidad import resolver_usuario
from autenticacion.models import Rol

Usuario = get_user_model()


def _texto_obligatorio(valor, mensaje):
    texto = (valor or '').strip()
    if not texto:
        raise forms.ValidationError(mensaje)
    return texto


def _clave_nueva(form, usuario=None):
    clave = form.cleaned_data.get('password1') or ''
    repetida = form.cleaned_data.get('password2') or ''
    if not clave and not repetida:
        return ''
    if clave != repetida:
        raise forms.ValidationError('Las dos contraseñas deben coincidir.')
    validate_password(clave, usuario)
    return clave


class LoginIdentidadForm(AuthenticationForm):
    def clean_username(self):
        crudo = (self.cleaned_data.get('username') or '').strip()
        usuario = resolver_usuario(crudo)
        return usuario.username if usuario is not None else crudo


class CuentaAdminForm(forms.Form):
    first_name = forms.CharField(
        label='Nombre',
        max_length=150,
        widget=forms.TextInput(attrs={'class': 'form-control'}),
    )
    last_name = forms.CharField(
        label='Apellido',
        max_length=150,
        widget=forms.TextInput(attrs={'class': 'form-control'}),
    )
    password1 = forms.CharField(
        label='Nueva contraseña',
        required=False,
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'autocomplete': 'new-password'}),
        help_text='Déjala en blanco si no quieres cambiarla.',
    )
    password2 = forms.CharField(
        label='Repite la contraseña',
        required=False,
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'autocomplete': 'new-password'}),
    )

    def clean_first_name(self):
        return _texto_obligatorio(self.cleaned_data.get('first_name'), 'Escribe el nombre.')

    def clean_last_name(self):
        return _texto_obligatorio(self.cleaned_data.get('last_name'), 'Escribe el apellido.')

    def clean(self):
        cleaned = super().clean()
        cleaned['password1'] = _clave_nueva(self, usuario=None)
        return cleaned


class VendedorForm(forms.Form):
    username = forms.CharField(
        label='Usuario',
        max_length=150,
        widget=forms.TextInput(attrs={'class': 'form-control', 'autocomplete': 'off'}),
        help_text='Con este nombre entra al sistema. También puede entrar con su nombre y apellido.',
    )
    first_name = forms.CharField(
        label='Nombre',
        max_length=150,
        widget=forms.TextInput(attrs={'class': 'form-control'}),
    )
    last_name = forms.CharField(
        label='Apellido',
        max_length=150,
        widget=forms.TextInput(attrs={'class': 'form-control'}),
    )
    is_active = forms.BooleanField(
        label='Puede entrar al sistema',
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
    )
    rol = forms.ChoiceField(
        label='Perfil',
        choices=(),
        initial='VENDEDOR',
        widget=forms.Select(attrs={'class': 'form-select'}),
        help_text='Solo el administrador ve esta pantalla y puede cambiar el perfil.',
    )
    password1 = forms.CharField(
        label='Contraseña',
        required=False,
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'autocomplete': 'new-password'}),
    )
    password2 = forms.CharField(
        label='Repite la contraseña',
        required=False,
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'autocomplete': 'new-password'}),
    )

    def __init__(self, *args, creando=False, instancia=None, **kwargs):
        self.creando = creando
        self.instancia = instancia
        super().__init__(*args, **kwargs)
        self.fields['rol'].choices = [
            (rol.codigo, rol.nombre) for rol in Rol.objects.order_by('nombre')
        ]
        if not creando:
            self.fields['password1'].help_text = 'Déjala en blanco si no quieres cambiarla.'

    def clean_first_name(self):
        return _texto_obligatorio(self.cleaned_data.get('first_name'), 'Escribe el nombre.')

    def clean_last_name(self):
        return _texto_obligatorio(self.cleaned_data.get('last_name'), 'Escribe el apellido.')

    def clean_username(self):
        username = (self.cleaned_data.get('username') or '').strip()
        if not username:
            raise forms.ValidationError('Escribe el usuario.')
        qs = Usuario.objects.filter(username__iexact=username)
        if self.instancia is not None:
            qs = qs.exclude(pk=self.instancia.pk)
        if qs.exists():
            raise forms.ValidationError('Ese usuario ya existe.')
        return username

    def clean(self):
        cleaned = super().clean()
        clave = _clave_nueva(self, usuario=self.instancia)
        if self.creando and not clave:
            self.add_error('password1', 'Escribe una contraseña para el vendedor nuevo.')
        cleaned['password1'] = clave
        return cleaned
