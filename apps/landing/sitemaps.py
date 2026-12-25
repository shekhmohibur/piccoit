from django.contrib.sitemaps import Sitemap
from django.urls import reverse


class StaticViewSitemap(Sitemap):
    priority = 0.8
    changefreq = 'weekly'

    def items(self):
        return [
            'landing:index',
            'services:list',
            'portfolio:list',
            'landing:consultation',
            'landing:about',
            'landing:privacy_policy',
            'landing:terms',
        ]

    def location(self, item):
        return reverse(item)