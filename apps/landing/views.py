from django.contrib import messages
from django.shortcuts import redirect, render
from django.urls import reverse

from apps.portfolio.models import Project
from apps.services.models import Service
from .models import Inquiry


def index(request):
    if request.method == 'POST':
        full_name = request.POST.get('full_name', '').strip()
        email = request.POST.get('email', '').strip().lower()
        company = request.POST.get('company', '').strip()
        service = request.POST.get('service', Inquiry.ServiceType.AUTOMATION)
        message = request.POST.get('message', '').strip()

        valid_services = {choice[0] for choice in Inquiry.ServiceType.choices}
        if service not in valid_services:
            service = Inquiry.ServiceType.AUTOMATION

        if full_name and email and message:
            Inquiry.objects.create(
                user=request.user if request.user.is_authenticated else None,
                full_name=full_name,
                email=email,
                company=company,
                service=service,
                message=message,
            )
            messages.success(
                request,
                'Thanks for reaching out to Piccoit. Our team will respond within 1 business day.',
            )
        else:
            messages.error(request, 'Please fill in your name, email, and project details.')

        return redirect(f"{reverse('landing:index')}#contact")

    active_services = Service.objects.filter(is_active=True)
    featured_projects = Project.objects.filter(is_featured=True)[:3]

    context = {
        'services': active_services,
        'featured_projects': featured_projects,
        'service_choices': Inquiry.ServiceType.choices,
    }
    return render(request, 'landing/index.html', context)