"""Маршруты приложения ratings (подключены с префиксом reviews/)."""

from django.urls import path

from . import views

app_name = "ratings"

urlpatterns = [
    path("", views.reviews, name="list"),
    path("new/", views.review_create, name="create"),
    path("statistics/", views.statistics, name="statistics"),
    path("<int:review_id>/", views.review_detail, name="detail"),
    path("<int:review_id>/edit/", views.review_edit, name="edit"),
    path("<int:review_id>/hide/", views.review_hide, name="hide"),
]
