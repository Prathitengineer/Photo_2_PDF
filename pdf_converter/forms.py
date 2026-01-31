from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth.models import User
from .models import Photo

class MultipleFileInput(forms.ClearableFileInput):
    allow_multiple_selected = True

class MultipleFileField(forms.FileField):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("widget", MultipleFileInput())
        super().__init__(*args, **kwargs)

    def clean(self, data, initial=None):
        single_file_clean = super().clean
        if isinstance(data, (list, tuple)):
            result = [single_file_clean(d, initial) for d in data]
        else:
            result = single_file_clean(data, initial)
        return result

class PhotoUploadForm(forms.Form):
    images = MultipleFileField(
        widget=MultipleFileInput(attrs={
            'class': 'form-control',
            'accept': 'image/*',
            'multiple': True
        }),
        label='Select multiple photos'
    )

class PhotoSequenceForm(forms.Form):
    pdf_name = forms.CharField(
        max_length=100,
        required=True,
        initial='converted_photos',
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter PDF file name'
        }),
        label='PDF File Name',
        help_text='The name for your downloaded PDF file (without .pdf extension)'
    )
    
    def __init__(self, *args, **kwargs):
        photos = kwargs.pop('photos', [])
        super(PhotoSequenceForm, self).__init__(*args, **kwargs)
        
        for i, photo in enumerate(photos):
            self.fields[f'order_{photo.id}'] = forms.IntegerField(
                initial=i + 1,
                min_value=1,
                max_value=len(photos),
                widget=forms.NumberInput(attrs={
                    'class': 'form-control order-input',
                    'data-photo-id': photo.id
                })
            )

# Simplified User Creation Form
class SimpleUserCreationForm(UserCreationForm):
    username = forms.CharField(
        max_length=150,
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Choose a username'
        }),
        help_text=''
    )
    
    password1 = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Create a password'
        }),
        help_text=''
    )
    
    password2 = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'form-control', 
            'placeholder': 'Confirm password'
        }),
        help_text=''
    )

    class Meta:
        model = User
        fields = ['username', 'password1', 'password2']
        
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Remove all help texts and validators that show warnings
        for field_name in self.fields:
            self.fields[field_name].help_text = ''
        
        # Remove complex password validation
        self.fields['password1'].validators = []
        self.fields['password2'].validators = []

# Simplified Login Form  
class SimpleAuthenticationForm(AuthenticationForm):
    username = forms.CharField(
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter your username'
        })
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter your password'
        })
    )
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.error_messages['invalid_login'] = 'Invalid username or password. Please try again.'