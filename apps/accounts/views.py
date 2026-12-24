from decimal import Decimal
from django.contrib import messages
from django.contrib.auth import get_user_model, login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.db.models import Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme

from apps.landing.models import Inquiry
from apps.portfolio.models import Project
from apps.services.models import Service
from .forms import (
    ClientRecordForm,
    LoginForm,
    ProfileUpdateForm,
    ProjectForm,
    ServiceForm,
    SignUpForm,
    StyledPasswordChangeForm,
    UserProfileDetailsForm,
)
from .models import ClientRecord, UserProfile

User = get_user_model()


def login_view(request):
    if request.user.is_authenticated:
        return redirect('accounts:dashboard')

    next_url = request.POST.get('next') or request.GET.get('next') or ''

    if request.method == 'POST':
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            if not form.cleaned_data.get('remember_me'):
                request.session.set_expiry(0)
            messages.success(request, f"Welcome back, {user.get_short_name() or user.username}.")
            if next_url and url_has_allowed_host_and_scheme(
                url=next_url,
                allowed_hosts={request.get_host()},
                require_https=request.is_secure(),
            ):
                return redirect(next_url)
            return redirect('accounts:dashboard')
    else:
        form = LoginForm(request)

    return render(request, 'accounts/login.html', {'form': form, 'next': next_url})


def signup_view(request):
    if request.user.is_authenticated:
        return redirect('accounts:dashboard')

    if request.method == 'POST':
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Your Piccoit client account has been created.')
            return redirect('accounts:dashboard')
    else:
        form = SignUpForm()

    return render(request, 'accounts/signup.html', {'form': form})


def logout_view(request):
    if request.method == 'POST':
        logout(request)
        messages.info(request, 'You have been signed out.')
        return redirect('landing:index')
    if request.user.is_authenticated:
        return redirect('accounts:dashboard')
    return redirect('landing:index')


def _render_dashboard(request, default_tab='overview'):
    user_profile, _ = UserProfile.objects.get_or_create(user=request.user)
    is_admin_user = request.user.is_staff or request.user.is_superuser

    valid_tabs = {'overview', 'profile', 'security'}
    if is_admin_user:
        valid_tabs.update({'services', 'projects', 'users'})

    active_tab = request.GET.get('tab', default_tab)
    if active_tab not in valid_tabs:
        active_tab = default_tab

    user_form = ProfileUpdateForm(instance=request.user)
    details_form = UserProfileDetailsForm(instance=user_profile)
    password_form = StyledPasswordChangeForm(request.user)
    service_form = ServiceForm()
    project_form = ProjectForm()
    client_form = ClientRecordForm()

    if request.method == 'POST':
        action = request.POST.get('action', '')

        if action == 'remove_avatar':
            if user_profile.avatar:
                user_profile.avatar.delete(save=True)
                messages.success(request, 'Profile photo removed.')
            return redirect(f"{reverse('accounts:dashboard')}?tab=profile")

        elif action == 'update_profile':
            active_tab = 'profile'
            user_form = ProfileUpdateForm(request.POST, instance=request.user)
            details_form = UserProfileDetailsForm(
                request.POST,
                request.FILES,
                instance=user_profile,
            )
            if user_form.is_valid() and details_form.is_valid():
                user_form.save()
                details_form.save()
                messages.success(request, 'Your profile has been updated.')
                return redirect(f"{reverse('accounts:dashboard')}?tab=profile")

        elif action == 'change_password':
            active_tab = 'security'
            password_form = StyledPasswordChangeForm(request.user, request.POST)
            if password_form.is_valid():
                user = password_form.save()
                update_session_auth_hash(request, user)
                messages.success(request, 'Your password has been updated.')
                return redirect(f"{reverse('accounts:dashboard')}?tab=security")

        elif is_admin_user and action == 'save_client':
            active_tab = 'overview'
            edit_id = request.POST.get('client_id', '').strip()
            instance = get_object_or_404(ClientRecord, pk=edit_id) if edit_id else None
            client_form = ClientRecordForm(request.POST, instance=instance)
            if client_form.is_valid():
                record = client_form.save()
                verb = 'updated' if instance else 'added'
                messages.success(request, f'Client "{record.client_name}" {verb} successfully.')
                return redirect('accounts:dashboard')

        elif is_admin_user and action == 'update_client_status':
            record = get_object_or_404(ClientRecord, pk=request.POST.get('client_id'))
            new_status = request.POST.get('payment_status', '')
            valid_statuses = {choice[0] for choice in ClientRecord.PaymentStatus.choices}
            if new_status in valid_statuses:
                record.payment_status = new_status
                record.save(update_fields=['payment_status'])
                messages.success(
                    request,
                    f'Payment status for "{record.client_name}" set to {record.get_payment_status_display()}.',
                )
            return redirect('accounts:dashboard')

        elif is_admin_user and action == 'delete_client':
            record = get_object_or_404(ClientRecord, pk=request.POST.get('client_id'))
            name = record.client_name
            record.delete()
            messages.success(request, f'Client record "{name}" deleted.')
            return redirect('accounts:dashboard')

        elif is_admin_user and action == 'add_service':
            active_tab = 'services'
            service_form = ServiceForm(request.POST)
            if service_form.is_valid():
                service = service_form.save()
                messages.success(request, f'Service "{service.name}" has been published.')
                return redirect(f"{reverse('accounts:dashboard')}?tab=services")

        elif is_admin_user and action == 'toggle_service':
            service = get_object_or_404(Service, pk=request.POST.get('service_id'))
            service.is_active = not service.is_active
            service.save(update_fields=['is_active'])
            state = 'activated' if service.is_active else 'hidden'
            messages.success(request, f'Service "{service.name}" {state}.')
            return redirect(f"{reverse('accounts:dashboard')}?tab=services")

        elif is_admin_user and action == 'delete_service':
            service = get_object_or_404(Service, pk=request.POST.get('service_id'))
            name = service.name
            service.delete()
            messages.success(request, f'Service "{name}" deleted.')
            return redirect(f"{reverse('accounts:dashboard')}?tab=services")

        elif is_admin_user and action == 'add_project':
            active_tab = 'projects'
            project_form = ProjectForm(request.POST)
            if project_form.is_valid():
                project = project_form.save()
                messages.success(request, f'Project "{project.title}" has been published.')
                return redirect(f"{reverse('accounts:dashboard')}?tab=projects")

        elif is_admin_user and action == 'toggle_project_featured':
            project = get_object_or_404(Project, pk=request.POST.get('project_id'))
            project.is_featured = not project.is_featured
            project.save(update_fields=['is_featured'])
            state = 'marked as featured' if project.is_featured else 'removed from featured'
            messages.success(request, f'Project "{project.title}" {state}.')
            return redirect(f"{reverse('accounts:dashboard')}?tab=projects")

        elif is_admin_user and action == 'delete_project':
            project = get_object_or_404(Project, pk=request.POST.get('project_id'))
            title = project.title
            project.delete()
            messages.success(request, f'Project "{title}" deleted.')
            return redirect(f"{reverse('accounts:dashboard')}?tab=projects")

        elif is_admin_user and action == 'update_user_role':
            target_user = get_object_or_404(User, pk=request.POST.get('user_id'))
            new_role = request.POST.get('role', 'client')

            if target_user.pk == request.user.pk:
                messages.error(request, 'You cannot change your own role.')
            elif target_user.is_superuser and not request.user.is_superuser:
                messages.error(request, 'Only superusers can modify another superuser.')
            elif new_role == 'superuser' and not request.user.is_superuser:
                messages.error(request, 'Only superusers can grant superuser privileges.')
            else:
                if new_role == 'superuser':
                    target_user.is_staff = True
                    target_user.is_superuser = True
                elif new_role == 'staff':
                    target_user.is_staff = True
                    target_user.is_superuser = False
                else:
                    target_user.is_staff = False
                    target_user.is_superuser = False
                target_user.save(update_fields=['is_staff', 'is_superuser'])
                messages.success(request, f'Updated role for @{target_user.username} to {new_role.title()}.')
            return redirect(f"{reverse('accounts:dashboard')}?tab=users")

        elif is_admin_user and action == 'toggle_user_active':
            target_user = get_object_or_404(User, pk=request.POST.get('user_id'))
            if target_user.pk == request.user.pk:
                messages.error(request, 'You cannot deactivate your own account.')
            elif target_user.is_superuser and not request.user.is_superuser:
                messages.error(request, 'Only superusers can modify another superuser.')
            else:
                target_user.is_active = not target_user.is_active
                target_user.save(update_fields=['is_active'])
                state = 'activated' if target_user.is_active else 'deactivated'
                messages.success(request, f'Account @{target_user.username} {state}.')
            return redirect(f"{reverse('accounts:dashboard')}?tab=users")

        elif is_admin_user and action == 'delete_user':
            target_user = get_object_or_404(User, pk=request.POST.get('user_id'))
            if target_user.pk == request.user.pk:
                messages.error(request, 'You cannot delete your own account.')
            elif target_user.is_superuser and not request.user.is_superuser:
                messages.error(request, 'Only superusers can delete another superuser.')
            else:
                username = target_user.username
                target_user.delete()
                messages.success(request, f'User @{username} has been deleted.')
            return redirect(f"{reverse('accounts:dashboard')}?tab=users")

    user_search = request.GET.get('q', '').strip()
    client_search = request.GET.get('client_q', '').strip()
    status_filter = request.GET.get('status', '').strip()

    if is_admin_user:
        inquiries = Inquiry.objects.select_related('user').order_by('-created_at')
        all_services = Service.objects.all()
        all_projects = Project.objects.all()
        all_users = User.objects.select_related('profile').order_by('-date_joined')
        if user_search:
            all_users = all_users.filter(
                Q(username__icontains=user_search)
                | Q(email__icontains=user_search)
                | Q(first_name__icontains=user_search)
                | Q(last_name__icontains=user_search)
            )

        base_clients = ClientRecord.objects.all()
        total_clients_count = base_clients.count()
        total_monthly_revenue = (
            base_clients.aggregate(total=Sum('monthly_amount'))['total'] or Decimal('0.00')
        )
        total_onetime_revenue = (
            base_clients.aggregate(total=Sum('one_time_bill'))['total'] or Decimal('0.00')
        )
        paid_clients_count = base_clients.filter(payment_status=ClientRecord.PaymentStatus.PAID).count()
        pending_payments_count = base_clients.filter(
            payment_status__in=[ClientRecord.PaymentStatus.PENDING, ClientRecord.PaymentStatus.OVERDUE]
        ).count()

        client_records = base_clients
        if client_search:
            client_records = client_records.filter(
                Q(client_name__icontains=client_search)
                | Q(address__icontains=client_search)
                | Q(service_name__icontains=client_search)
                | Q(phone__icontains=client_search)
                | Q(email__icontains=client_search)
            )
        if status_filter:
            client_records = client_records.filter(payment_status=status_filter)
    else:
        inquiry_filter = Q(user=request.user)
        if request.user.email:
            inquiry_filter |= Q(user__isnull=True, email__iexact=request.user.email)
        inquiries = Inquiry.objects.filter(inquiry_filter).order_by('-created_at')
        all_services = Service.objects.none()
        all_projects = Project.objects.none()
        all_users = User.objects.none()
        client_records = ClientRecord.objects.none()
        total_clients_count = 0
        total_monthly_revenue = Decimal('0.00')
        total_onetime_revenue = Decimal('0.00')
        paid_clients_count = 0
        pending_payments_count = 0

    context = {
        'active_tab': active_tab,
        'is_admin_user': is_admin_user,
        'inquiries': inquiries,
        'inquiry_count': inquiries.count(),
        'total_users': User.objects.count() if is_admin_user else 0,
        'active_services_count': Service.objects.filter(is_active=True).count() if is_admin_user else 0,
        'portfolio_count': Project.objects.count() if is_admin_user else 0,
        'all_services': all_services,
        'all_projects': all_projects,
        'all_users': all_users,
        'user_search': user_search,
        'client_records': client_records,
        'total_clients_count': total_clients_count,
        'total_monthly_revenue': total_monthly_revenue,
        'total_onetime_revenue': total_onetime_revenue,
        'paid_clients_count': paid_clients_count,
        'pending_payments_count': pending_payments_count,
        'client_search': client_search,
        'status_filter': status_filter,
        'payment_status_choices': ClientRecord.PaymentStatus.choices,
        'client_form': client_form,
        'service_form': service_form,
        'project_form': project_form,
        'user_profile': user_profile,
        'user_form': user_form,
        'details_form': details_form,
        'password_form': password_form,
    }
    return render(request, 'accounts/dashboard.html', context)


@login_required
def dashboard(request):
    return _render_dashboard(request, default_tab='overview')


@login_required
def profile(request):
    return _render_dashboard(request, default_tab='profile')