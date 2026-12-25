from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, PasswordChangeForm, UserCreationForm
from apps.landing.models import SiteSettings
from apps.portfolio.models import Project
from apps.services.models import Service
from .models import ClientRecord, ServiceOrder, UserProfile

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


class ServiceOrderForm(forms.ModelForm):
    class Meta:
        model = ServiceOrder
        fields = (
            'service',
            'deliverable_type',
            'project_title',
            'billing_preference',
            'budget',
            'timeline',
            'client_name',
            'email',
            'phone',
            'address',
            'requirements',
        )
        widgets = {
            'service': forms.Select(attrs={'class': INPUT_CLASSES}),
            'deliverable_type': forms.Select(attrs={'class': INPUT_CLASSES}),
            'project_title': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'e.g., Company Website, Inventory App, Invoice Automation'}),
            'billing_preference': forms.Select(attrs={'class': INPUT_CLASSES}),
            'budget': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'Estimated budget (optional)'}),
            'timeline': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'e.g., 4 Weeks, 3 Months, Ongoing'}),
            'client_name': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'Your name or company name'}),
            'email': forms.EmailInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'Work email'}),
            'phone': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'Phone number'}),
            'address': forms.Textarea(attrs={'class': INPUT_CLASSES, 'rows': 2, 'placeholder': 'Business or billing address'}),
            'requirements': forms.Textarea(attrs={'class': INPUT_CLASSES, 'rows': 4, 'placeholder': 'Describe the features, integrations, or workflow you want built...'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['service'].queryset = Service.objects.filter(is_active=True)
        self.fields['service'].required = False
        self.fields['service'].empty_label = 'Custom / General Request'

class SiteSettingsForm(forms.ModelForm):
    class Meta:
        model = SiteSettings
        fields = (
            'site_name',
            'tagline',
            'logo',
            'favicon',
            'hero_badge',
            'hero_title',
            'hero_subtitle',
            'cta_title',
            'cta_subtitle',
            'contact_email',
            'contact_phone',
            'office_address',
            'business_hours',
            'linkedin_url',
            'github_url',
            'facebook_url',
            'twitter_url',
            'meta_description',
            'footer_copyright',
            'accepting_orders',
            'accepting_consultations',
            'show_portfolio_section',
            'adsense_enabled',
            'adsense_client_id',
            'ads_txt_content',
        )
        widgets = {
            'site_name': forms.TextInput(attrs={'class': INPUT_CLASSES}),
            'tagline': forms.TextInput(attrs={'class': INPUT_CLASSES}),
            'logo': forms.FileInput(attrs={'accept': 'image/*', 'class': 'text-xs text-zinc-600 file:mr-3 file:py-2 file:px-3.5 file:rounded-lg file:border-0 file:text-xs file:font-semibold file:bg-zinc-950 file:text-white hover:file:bg-zinc-800 cursor-pointer'}),
            'favicon': forms.FileInput(attrs={'accept': 'image/*', 'class': 'text-xs text-zinc-600 file:mr-3 file:py-2 file:px-3.5 file:rounded-lg file:border-0 file:text-xs file:font-semibold file:bg-zinc-950 file:text-white hover:file:bg-zinc-800 cursor-pointer'}),
            'hero_badge': forms.TextInput(attrs={'class': INPUT_CLASSES}),
            'hero_title': forms.TextInput(attrs={'class': INPUT_CLASSES}),
            'hero_subtitle': forms.Textarea(attrs={'class': INPUT_CLASSES, 'rows': 3}),
            'cta_title': forms.TextInput(attrs={'class': INPUT_CLASSES}),
            'cta_subtitle': forms.Textarea(attrs={'class': INPUT_CLASSES, 'rows': 2}),
            'contact_email': forms.EmailInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'hello@piccoit.com'}),
            'contact_phone': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': '+880 1XXX-XXXXXX'}),
            'office_address': forms.Textarea(attrs={'class': INPUT_CLASSES, 'rows': 2, 'placeholder': 'Office address'}),
            'business_hours': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'Sun–Thu, 9:00 AM – 6:00 PM'}),
            'linkedin_url': forms.URLInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'https://linkedin.com/company/...'}),
            'github_url': forms.URLInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'https://github.com/...'}),
            'facebook_url': forms.URLInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'https://facebook.com/...'}),
            'twitter_url': forms.URLInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'https://x.com/...'}),
            'meta_description': forms.Textarea(attrs={'class': INPUT_CLASSES, 'rows': 2}),
            'footer_copyright': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'Leave blank for default'}),
            'accepting_orders': forms.CheckboxInput(attrs={'class': CHECKBOX_CLASSES}),
            'accepting_consultations': forms.CheckboxInput(attrs={'class': CHECKBOX_CLASSES}),
            'show_portfolio_section': forms.CheckboxInput(attrs={'class': CHECKBOX_CLASSES}),
            'adsense_enabled': forms.CheckboxInput(attrs={'class': CHECKBOX_CLASSES}),
            'adsense_client_id': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'ca-pub-XXXXXXXXXXXXXXXX'}),
            'ads_txt_content': forms.Textarea(attrs={'class': INPUT_CLASSES, 'rows': 2, 'placeholder': 'google.com, pub-XXXXXXXXXXXXXXXX, DIRECT, f08c47fec0942fa0'}),
        }