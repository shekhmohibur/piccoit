from django.contrib import messages
from django.shortcuts import redirect, render
from django.urls import reverse

from apps.portfolio.models import Project
from apps.services.models import Service
from .models import Inquiry


def _get_user_defaults(user):
    if not user.is_authenticated:
        return {'full_name': '', 'email': '', 'company': ''}

    profile = getattr(user, 'profile', None)
    return {
        'full_name': user.get_full_name() or user.username,
        'email': user.email or '',
        'company': getattr(profile, 'company', '') if profile else '',
    }


def _handle_inquiry_post(request):
    full_name = request.POST.get('full_name', '').strip()
    email = request.POST.get('email', '').strip().lower()
    company = request.POST.get('company', '').strip()
    service = request.POST.get('service', Inquiry.ServiceType.AUTOMATION)
    message = request.POST.get('message', '').strip()

    valid_services = {choice[0] for choice in Inquiry.ServiceType.choices}
    if service not in valid_services:
        service = Inquiry.ServiceType.AUTOMATION

    form_data = {
        'full_name': full_name,
        'email': email,
        'company': company,
        'service': service,
        'message': message,
    }

    errors = []
    if not full_name:
        errors.append('Please enter your full name.')
    if not email or '@' not in email:
        errors.append('Please enter a valid work email address.')
    if not message:
        errors.append('Please provide brief details about your project.')

    if errors:
        return False, form_data, errors

    Inquiry.objects.create(
        user=request.user if request.user.is_authenticated else None,
        full_name=full_name,
        email=email,
        company=company,
        service=service,
        message=message,
    )
    return True, form_data, []


def index(request):
    defaults = _get_user_defaults(request.user)
    form_data = {
        **defaults,
        'service': Inquiry.ServiceType.AUTOMATION,
        'message': '',
    }

    if request.method == 'POST':
        ok, form_data, errors = _handle_inquiry_post(request)
        if ok:
            messages.success(
                request,
                'Your consultation request has been received. Our team will respond within 1 business day.',
            )
            return redirect(f"{reverse('landing:index')}#contact")
        for err in errors:
            messages.error(request, err)

    active_services = Service.objects.filter(is_active=True)
    featured_projects = Project.objects.filter(is_featured=True)[:3]

    context = {
        'services': active_services,
        'featured_projects': featured_projects,
        'service_choices': Inquiry.ServiceType.choices,
        'form_data': form_data,
    }
    return render(request, 'landing/index.html', context)


def consultation(request):
    defaults = _get_user_defaults(request.user)
    requested_service = request.GET.get('service', '').strip()
    valid_services = {choice[0] for choice in Inquiry.ServiceType.choices}

    form_data = {
        **defaults,
        'service': requested_service if requested_service in valid_services else Inquiry.ServiceType.AUTOMATION,
        'message': '',
    }

    if request.method == 'POST':
        ok, form_data, errors = _handle_inquiry_post(request)
        if ok:
            messages.success(
                request,
                'Your consultation is booked. Our engineering team will reach out within 1 business day.',
            )
            return redirect('landing:consultation')
        for err in errors:
            messages.error(request, err)

    context = {
        'service_choices': Inquiry.ServiceType.choices,
        'active_services': Service.objects.filter(is_active=True),
        'form_data': form_data,
    }
    return render(request, 'landing/consultation.html', context)