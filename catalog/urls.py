"""Маршруты приложения catalog (подключены с префиксом games/)."""

from django.urls import path

from . import views

app_name = "catalog"

urlpatterns = [
    path("", views.games, name="list"),
    path("new/", views.game_create, name="create"),
    path("search/", views.game_search, name="search"),
    # Старые адреса /games/<id>/ из ПР5–ПР9 перенаправляются на адрес со slug.
    path("<int:game_id>/", views.game_redirect, name="detail_by_id"),
    path("<slug:slug>/", views.GameDetailView.as_view(), name="detail"),
]
