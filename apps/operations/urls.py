"""Operations URL routing."""

from django.urls import path

from apps.operations.views import (
    operations_entry,
    revenue_entry_list,
    review_export,
    review_list,
)

app_name = "operations"

urlpatterns = [
    path("review/", review_list, name="review"),
    path("review/export/", review_export, name="review_export"),
    path("revenue/", revenue_entry_list, name="revenue"),
    path("entry/", operations_entry, name="entry"),
]
