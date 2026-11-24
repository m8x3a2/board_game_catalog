"""Форма добавления настольной игры с необязательным изображением."""

from django import forms
from django.utils import timezone

from .models import Game


class GameForm(forms.ModelForm):
    """Добавить игру и при необходимости загрузить изображение."""

    class Meta:
        """Поля модели, доступные в форме добавления."""

        model = Game
        fields = ("title", "category", "release_year", "image")
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-control"}),
            "category": forms.Select(attrs={"class": "form-select"}),
            "release_year": forms.NumberInput(
                attrs={"class": "form-control", "min": 1},
            ),
            "image": forms.ClearableFileInput(attrs={"class": "form-control"}),
        }

    def clean_release_year(self):
        """Проверить, что игра уже выпущена."""
        year = self.cleaned_data["release_year"]
        if not 1 <= year <= timezone.localdate().year:
            raise forms.ValidationError("Укажите год выпуска от 1 до текущего года.")
        return year
