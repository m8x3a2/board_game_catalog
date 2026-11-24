"""Корневая маршрутизация URL Django-проекта «Каталог настольных игр»."""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

# Заголовки административной панели на русском языке.
admin.site.site_header = "Администрирование каталога настольных игр"
admin.site.site_title = "Каталог настольных игр"
admin.site.index_title = "Управление данными каталога"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("homepage.urls")),
    path("games/", include("catalog.urls")),
    path("reviews/", include("ratings.urls")),
]

# Маршруты панели отладки подключаются только в режиме разработки.
if settings.DEBUG:
    urlpatterns += [
        path("__debug__/", include("debug_toolbar.urls")),
    ]
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

handler404 = "homepage.views.page_not_found"
