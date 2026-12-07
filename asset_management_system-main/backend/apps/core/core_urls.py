# apps/core/urls.py

from django.urls import path
from apps.core.views import CountryCodeListView

urlpatterns = [
    path('phone/country-codes/', CountryCodeListView.as_view(), name='country-codes'),
]
