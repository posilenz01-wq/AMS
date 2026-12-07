from django.urls import path, include
from rest_framework.routers import DefaultRouter

from apps.transactions.views import (
    TransactionViewSet,
    TransactionTypeViewSet,
)


router = DefaultRouter()
router.register(r"transactions", TransactionViewSet, basename="transaction")
router.register(
    r"transaction-types", TransactionTypeViewSet, basename="transaction-type"
)

urlpatterns = [
    path("", include(router.urls)),
]
