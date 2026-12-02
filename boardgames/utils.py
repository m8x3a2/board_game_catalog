"""Общие настройки контекста и пагинации классовых представлений."""


class DataMixin:
    """Передать заголовок в шаблон и задать размер страницы списка."""

    title_page = ""
    paginate_by = 5

    def get_mixin_context(self, context):
        """Добавить заголовок по умолчанию, сохранив динамический заголовок."""
        context.setdefault("title", self.title_page)
        return context

    def get_context_data(self, **kwargs):
        """Дополнить стандартный контекст Django."""
        return self.get_mixin_context(super().get_context_data(**kwargs))
