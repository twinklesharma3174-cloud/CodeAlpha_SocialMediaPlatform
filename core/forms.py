from .models import Profile, Post
from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User


class SignUpForm(UserCreationForm):
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ('username', 'email', 'password1', 'password2')
from django.contrib.auth.forms import AuthenticationForm


class LoginForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].widget.attrs['placeholder'] = 'Username'
        self.fields['password'].widget.attrs['placeholder'] = 'Password'

class StyledSignUpForm(SignUpForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].widget.attrs['placeholder'] = 'Username'
        self.fields['email'].widget.attrs['placeholder'] = 'Email'
        self.fields['password1'].widget.attrs['placeholder'] = 'Password'
        self.fields['password2'].widget.attrs['placeholder'] = 'Confirm password'

class ProfileForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = ('avatar', 'full_name', 'bio', 'website')
        widgets = {
            'avatar': forms.FileInput(attrs={'accept': 'image/*', 'id': 'avatar-input'}),
            'full_name': forms.TextInput(attrs={'placeholder': 'Your name'}),
            'bio': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Write something about yourself...'}),
            'website': forms.URLInput(attrs={'placeholder': 'https://'}),
        }
class PostForm(forms.ModelForm):
    class Meta:
        model = Post
        fields = ('content', 'image')
        widgets = {
            'content': forms.Textarea(attrs={'rows': 3, 'placeholder': "Write a caption..."}),
            'image': forms.FileInput(attrs={'accept': 'image/*', 'id': 'post-image'}),
        }

    def clean(self):
        cleaned = super().clean()
        if not cleaned.get('content', '').strip() and not cleaned.get('image'):
            raise forms.ValidationError('Add a photo or write something.')
        return cleaned