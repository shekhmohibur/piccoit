from django.shortcuts import get_object_or_404, render
from .models import Project


def portfolio_list(request):
    selected_category = request.GET.get('category', '').strip()
    projects = Project.objects.all()
    if selected_category:
        projects = projects.filter(category__iexact=selected_category)

    categories = (
        Project.objects.exclude(category='')
        .values_list('category', flat=True)
        .distinct()
        .order_by('category')
    )

    context = {
        'projects': projects,
        'categories': categories,
        'selected_category': selected_category,
    }
    return render(request, 'portfolio/list.html', context)


def portfolio_detail(request, slug):
    project = get_object_or_404(Project, slug=slug)
    other_projects = Project.objects.exclude(pk=project.pk)[:3]
    context = {
        'project': project,
        'other_projects': other_projects,
    }
    return render(request, 'portfolio/detail.html', context)