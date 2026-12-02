"""Формы фильтрации и сохранения отзывов."""

from django import forms
from django.core.exceptions import ValidationError

from catalog.models import Category
from members.models import User

from .models import MAX_SCORE, MIN_SCORE, Review

REVIEW_SORT_FIELDS = {
    "id": ("id",),
    "score": ("-score", "id"),
    "game": ("game__title", "id"),
    "user": ("user__name", "id"),
}
REVIEW_SORT_CHOICES = (
    ("id", "порядку добавления"),
    ("score", "оценке (сначала высокие)"),
    ("game", "игре"),
    ("user", "пользователю"),
)
DEFAULT_REVIEW_SORT = "id"
MAX_COMMENT_LENGTH = 1000


class ReviewFilterForm(forms.Form):
    """Проверить параметры поиска, фильтрации и сортировки отзывов."""

    q = forms.CharField(
        label="Поиск", required=False, max_length=250,
        widget=forms.TextInput(attrs={
            "class": "form-control", "placeholder": "игра, автор или текст отзыва",
        }),
    )
    category = forms.ModelChoiceField(
        label="Категория игры", required=False, empty_label="Все категории",
        queryset=Category.objects.all(),
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    user = forms.ModelChoiceField(
        label="Пользователь", required=False, empty_label="Все пользователи",
        queryset=User.objects.all(),
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    min_score = forms.TypedChoiceField(
        label="Оценка от", required=False, coerce=int, empty_value=None,
        choices=[("", "Любая"), *((i, i) for i in range(MIN_SCORE, MAX_SCORE + 1))],
        error_messages={
            "invalid_choice": (
                f"Оценка должна быть числом от {MIN_SCORE} до {MAX_SCORE}."
            ),
        },
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    sort = forms.ChoiceField(
        label="Сортировать по", required=False, initial=DEFAULT_REVIEW_SORT,
        choices=REVIEW_SORT_CHOICES,
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    with_comment = forms.BooleanField(
        label="Только с комментарием", required=False,
        widget=forms.CheckboxInput(attrs={"class": "form-check-input"}),
    )


class ReviewForm(forms.ModelForm):
    """Проверить и сохранить данные нового или редактируемого отзыва."""

    def __init__(self, *args, author=None, **kwargs):
        """Принять автора нового отзыва из представления."""
        super().__init__(*args, **kwargs)
        self.author = author

    class Meta:
        """Поля отзыва, которыми управляет пользователь формы."""

        model = Review
        fields = ("game", "score", "comment")
        widgets = {
            "game": forms.Select(attrs={"class": "form-select"}),
            "score": forms.NumberInput(attrs={"class": "form-control"}),
            "comment": forms.Textarea(attrs={
                "class": "form-control", "rows": 4, "maxlength": MAX_COMMENT_LENGTH,
                "placeholder": "Что понравилось или не понравилось в игре?",
            }),
        }
        help_texts = {
            "comment": f"Необязательное поле, до {MAX_COMMENT_LENGTH} символов.",
        }

    def clean_comment(self):
        """Проверить длину необязательного комментария."""
        comment = self.cleaned_data["comment"]
        if len(comment) > MAX_COMMENT_LENGTH:
            raise ValidationError(
                f"Комментарий должен быть не длиннее {MAX_COMMENT_LENGTH} символов.",
            )
        return comment

    def clean(self):
        """Исключить второй опубликованный отзыв той же пары игры и автора."""
        data = super().clean()
        author_id = self.instance.user_id if self.instance.pk else getattr(
            self.author, "pk", None,
        )
        if author_id is None:
            raise ValidationError(
                "Свяжите учётную запись с пользователем каталога через администратора.",
            )
        game = data.get("game")
        if game:
            published = Review.objects.published().for_game(game).filter(
                user_id=author_id,
            )
            if published.exclude(pk=self.instance.pk).exists():
                raise ValidationError(
                    "У этого пользователя уже есть опубликованный отзыв на эту игру.",
                )
        return data
