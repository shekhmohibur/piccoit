from django.contrib import messages
from django.shortcuts import redirect, render
from django.http import HttpResponse
from apps.portfolio.models import Project
from apps.services.models import Service
from .models import Inquiry, SiteSettings
from django.conf import settings
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.http import HttpResponse, JsonResponse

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

    inquiry = Inquiry.objects.create(
            user=request.user if request.user.is_authenticated else None,
            full_name=full_name,
            email=email,
            company=company,
            service=service,
            message=message,
        )

    site_settings_obj = SiteSettings.load()
    site_name = site_settings_obj.site_name or 'Piccoit'

# 1. Return confirmation email to the client (HTML + plain-text fallback)
    html_message = render_to_string(
        'landing/emails/inquiry_confirmation.html',
        {
            'inquiry': inquiry,
            'site_name': site_name,
        },
    )

    send_mail(
        subject=f"We received your inquiry — {site_name}",
        message=(
            f"Hi {inquiry.full_name},\n\n"
            f"Thank you for contacting {site_name}. We have received your consultation request "
            f"regarding {inquiry.get_service_display()}.\n\n"
            f"Your message:\n{inquiry.message}\n\n"
            f"Our team will review your details and get back to you shortly.\n\n"
            f"Best regards,\n"
            f"{site_name} Team"
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[inquiry.email],
        html_message=html_message,
        fail_silently=True,
    )

    # 2. Notification email to your admin contact email (if configured in Site Settings)
    if site_settings_obj.contact_email:
        send_mail(
            subject=f"New Inquiry from {inquiry.full_name} ({inquiry.get_service_display()})",
            message=(
                f"Name: {inquiry.full_name}\n"
                f"Email: {inquiry.email}\n"
                f"Company: {inquiry.company or 'N/A'}\n"
                f"Service: {inquiry.get_service_display()}\n\n"
                f"Message:\n{inquiry.message}"
            ),
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[site_settings_obj.contact_email],
            fail_silently=True,
        )
        
    return True, form_data, []


def index(request):
    active_services = Service.objects.filter(is_active=True)[:8]
    featured_projects = Project.objects.filter(is_featured=True)[:3]

    context = {
        'services': active_services,
        'featured_projects': featured_projects,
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
        is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'

        if ok:
            success_msg = 'Your consultation is booked. Our engineering team will reach out within 1 business day.'
            if is_ajax:
                return JsonResponse({'ok': True, 'message': success_msg})
            messages.success(request, success_msg)
            return redirect('landing:consultation')

        if is_ajax:
            return JsonResponse({'ok': False, 'errors': errors}, status=400)
        for err in errors:
            messages.error(request, err)

    context = {
        'service_choices': Inquiry.ServiceType.choices,
        'active_services': Service.objects.filter(is_active=True),
        'form_data': form_data,
    }
    return render(request, 'landing/consultation.html', context)

def ads_txt(request):
    settings_obj = SiteSettings.load()
    if settings_obj.ads_txt_content.strip():
        content = settings_obj.ads_txt_content.strip()
    elif settings_obj.adsense_client_id.strip():
        pub_id = settings_obj.adsense_client_id.strip().replace('ca-', '')
        content = f"google.com, {pub_id}, DIRECT, f08c47fec0942fa0"
    else:
        content = ""
    return HttpResponse(content, content_type="text/plain; charset=utf-8")


def robots_txt(request):
    lines = [
        "User-agent: Mediapartners-Google",
        "Allow: /",
        "",
        "User-agent: *",
        "Allow: /",
        "Disallow: /admin/",
        "Disallow: /accounts/",
        "Sitemap: https://piccoit.com/sitemap.xml",
    ]
    return HttpResponse("\n".join(lines), content_type="text/plain; charset=utf-8")


def about(request):
    return render(request, 'landing/about.html')


def privacy_policy(request):
    return render(request, 'landing/privacy_policy.html')


def terms(request):
    return render(request, 'landing/terms.html')