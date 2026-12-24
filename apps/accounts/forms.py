from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, PasswordChangeForm, UserCreationForm

from apps.portfolio.models import Project
from apps.services.models import Service
from .models import ClientRecord, UserProfile

User = get_user_model()

INPUT_CLASSES = (
    'w-full px-4 py-2.5 rounded-xl border border-zinc-300 bg-white text-zinc-900 '
    'placeholder-zinc-400 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-600/25 focus:border-emerald-600 transition'
)

PASSWORD_INPUT_CLASSES = (
    'w-full pl-4 pr-11 py-2.5 rounded-xl border border-zinc-300 bg-white text-zinc-900 '
    'placeholder-zinc-400 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-600/25 focus:border-emerald-600 transition'
)

CHECKBOX_CLASSES = (
    'w-4 h-4 rounded border-zinc-300 text-emerald-600 focus:ring-emerald-600 accent-emerald-600 cursor-pointer'
)


class LoginForm(AuthenticationForm):
    remember_me = forms.BooleanField(
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs={'class': CHECKBOX_CLASSES}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].widget.attrs.update({
            'class': INPUT_CLASSES,
            'placeholder': 'Enter your username',
            'autocomplete': 'username',
        })
        self.fields['password'].widget.attrs.update({
            'class': PASSWORD_INPUT_CLASSES,
            'placeholder': 'Enter your password',
            'autocomplete': 'current-password',
        })


class SignUpForm(UserCreationForm):
    first_name = forms.CharField(
        max_length=150,
        required=True,
        widget=forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'First name', 'autocomplete': 'given-name'}),
    )
    last_name = forms.CharField(
        max_length=150,
        required=True,
        widget=forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'Last name', 'autocomplete': 'family-name'}),
    )
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'you@company.com', 'autocomplete': 'email'}),
    )

    class Meta:
        model = User
        fields = ('username', 'first_name', 'last_name', 'email', 'password1', 'password2')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].widget.attrs.update({
            'class': INPUT_CLASSES,
            'placeholder': 'Choose a username',
            'autocomplete': 'username',
        })
        self.fields['password1'].widget.attrs.update({
            'class': PASSWORD_INPUT_CLASSES,
            'placeholder': 'Create a strong password',
            'autocomplete': 'new-password',
        })
        self.fields['password2'].widget.attrs.update({
            'class': PASSWORD_INPUT_CLASSES,
            'placeholder': 'Confirm your password',
            'autocomplete': 'new-password',
        })

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('An account with this email address already exists.')
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        user.first_name = self.cleaned_data['first_name'].strip()
        user.last_name = self.cleaned_data['last_name'].strip()
        if commit:
            user.save()
        return user


class ProfileUpdateForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'email')
        widgets = {
            'first_name': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'First name'}),
            'last_name': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'Last name'}),
            'email': forms.EmailInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'Work email address'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['email'].required = True

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError('Another account is already using this email address.')
        return email


class UserProfileDetailsForm(forms.ModelForm):
    class Meta:
        model = UserProfile
        fields = ('avatar', 'company', 'job_title', 'phone')
        widgets = {
            'avatar': forms.FileInput(attrs={'accept': 'image/*', 'id': 'avatar-input', 'class': 'hidden'}),
            'company': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'Company name (optional)'}),
            'job_title': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'Role or job title (optional)'}),
            'phone': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'Phone number (optional)'}),
        }

    def clean_avatar(self):
        avatar = self.cleaned_data.get('avatar')
        if avatar and hasattr(avatar, 'size') and avatar.size > 3 * 1024 * 1024:
            raise forms.ValidationError('Avatar image must be smaller than 3 MB.')
        return avatar


class StyledPasswordChangeForm(PasswordChangeForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['old_password'].widget.attrs.update({
            'class': PASSWORD_INPUT_CLASSES,
            'placeholder': 'Current password',
            'autocomplete': 'current-password',
        })
        self.fields['new_password1'].widget.attrs.update({
            'class': PASSWORD_INPUT_CLASSES,
            'placeholder': 'New password',
            'autocomplete': 'new-password',
        })
        self.fields['new_password2'].widget.attrs.update({
            'class': PASSWORD_INPUT_CLASSES,
            'placeholder': 'Confirm new password',
            'autocomplete': 'new-password',
        })


class ServiceForm(forms.ModelForm):
    class Meta:
        model = Service
        fields = ('name', 'icon', 'short_description', 'description', 'order', 'is_active')
        widgets = {
            'name': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'e.g., Workflow Automation'}),
            'icon': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'Short code or symbol (optional)'}),
            'short_description': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'One-line summary shown on cards'}),
            'description': forms.Textarea(attrs={'class': INPUT_CLASSES, 'rows': 4, 'placeholder': 'Full service overview and deliverables...'}),
            'order': forms.NumberInput(attrs={'class': INPUT_CLASSES, 'min': 0}),
            'is_active': forms.CheckboxInput(attrs={'class': CHECKBOX_CLASSES}),
        }


class ProjectForm(forms.ModelForm):
    class Meta:
        model = Project
        fields = ('title', 'client', 'category', 'completed_date', 'description', 'order', 'is_featured')
        widgets = {
            'title': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'e.g., Automated Invoice Pipeline'}),
            'client': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'Client or organization name'}),
            'category': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'e.g., Automation, ERP, Cloud IT'}),
            'completed_date': forms.DateInput(attrs={'class': INPUT_CLASSES, 'type': 'date'}),
            'description': forms.Textarea(attrs={'class': INPUT_CLASSES, 'rows': 4, 'placeholder': 'Describe the challenge, solution, and outcome...'}),
            'order': forms.NumberInput(attrs={'class': INPUT_CLASSES, 'min': 0}),
            'is_featured': forms.CheckboxInput(attrs={'class': CHECKBOX_CLASSES}),
        }


class ClientRecordForm(forms.ModelForm):
    class Meta:
        model = ClientRecord
        fields = (
            'client_name',
            'phone',
            'email',
            'address',
            'deliverable_type',
            'service_name',
            'billing_type',
            'monthly_amount',
            'one_time_bill',
            'payment_status',
            'duration',
            'start_date',
            'next_due_date',
            'notes',
        )
        widgets = {
            'client_name': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'Client or company name'}),
            'phone': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'Phone number (optional)'}),
            'email': forms.EmailInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'Client email (optional)'}),
            'address': forms.Textarea(attrs={'class': INPUT_CLASSES, 'rows': 2, 'placeholder': 'Full office or billing address'}),
            'deliverable_type': forms.Select(attrs={'class': INPUT_CLASSES}),
            'service_name': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'e.g., E-Commerce Website, ERP Automation, Mobile App'}),
            'billing_type': forms.Select(attrs={'class': INPUT_CLASSES}),
            'monthly_amount': forms.NumberInput(attrs={'class': INPUT_CLASSES, 'step': '0.01', 'min': '0', 'placeholder': '0.00'}),
            'one_time_bill': forms.NumberInput(attrs={'class': INPUT_CLASSES, 'step': '0.01', 'min': '0', 'placeholder': '0.00'}),
            'payment_status': forms.Select(attrs={'class': INPUT_CLASSES}),
            'duration': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'e.g., 12 Months, Ongoing, 3 Months'}),
            'start_date': forms.DateInput(attrs={'class': INPUT_CLASSES, 'type': 'date'}),
            'next_due_date': forms.DateInput(attrs={'class': INPUT_CLASSES, 'type': 'date'}),
            'notes': forms.Textarea(attrs={'class': INPUT_CLASSES, 'rows': 2, 'placeholder': 'Extra billing or project notes (optional)'}),
        }