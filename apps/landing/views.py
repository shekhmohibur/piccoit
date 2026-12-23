from django.contrib import messages
from django.shortcuts import redirect, render
from .models import Subscriber

def index(request):
    if request.method == 'POST':
        email = request.POST.get('email', '').strip().lower()
        if email:
            _, created = Subscriber.objects.get_or_create(email=email)
            if created:
                messages.success(request, "You're on the list! Thanks for signing up.")
            else:
                messages.info(request, "That email is already subscribed.")
        return redirect('landing:index')

    return render(request, 'landing/index.html')