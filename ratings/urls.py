"""Маршруты приложения ratings (подключены с префиксом reviews/)."""

from django.urls import path

from . import views

app_name = "ratings"

urlpatterns = [
    path("", views.ReviewListView.as_view(), name="list"),
    path("new/", views.ReviewCreateView.as_view(), name="create"),
    path("statistics/", views.statistics, name="statistics"),
    path("<int:review_id>/", views.ReviewDetailView.as_view(), name="detail"),
    path("<int:review_id>/edit/", views.ReviewUpdateView.as_view(), name="edit"),
    path("<int:review_id>/hide/", views.review_hide, name="hide"),
]
