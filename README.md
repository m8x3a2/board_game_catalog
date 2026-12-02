# Каталог настольных игр

## Назначение
Приложение предназначено для ведения каталога настольных игр: хранения информации об играх, их категориях, а также отзывов пользователей с числовой оценкой от 0 до 10.

Консольная версия приложения (ПР3) дополнена веб-интерфейсом на Django (ПР5),
который в ПР6 переведён на систему шаблонов Django (Django Template Language),
в ПР7 получал данные из SQLite SQL-запросами через `sqlite3`,
а в ПР9 работает с базой данных через модели и запросы Django ORM.

Приложение позволяет:
- просматривать список игр в браузере;
- просматривать карточку конкретной игры: категорию, год выпуска, средний рейтинг и отзывы;
- просматривать список игр с сортировкой по названию, году, оценке или категории;
- просматривать список отзывов с поиском, фильтрами, сортировкой и постраничным выводом;
- добавлять, редактировать и скрывать отзывы после входа с соответствующими правами;
- добавлять настольные игры с изображением и просматривать его в карточке игры;
- просматривать конкретный отзыв со ссылкой на игру;
- подбирать игры по части названия, категории, году выпуска и минимальной оценке;
- смотреть статистику каталога: оценки, категории, активность пользователей, популярные игры;
- искать и сортировать игры (консольная версия);
- добавлять отзыв с оценкой от 0 до 10 (консольная версия);
- хранить данные в базе данных SQLite через Django ORM (веб-версия) и в JSON (консольная версия).

## Используемые технологии
- Python 3;
- Django 5.2 — веб-фреймворк;
- Django Template Language (DTL) — шаблоны страниц;
- HTML5 — разметка веб-страниц;
- CSS3 — собственные стили проекта (static-файлы);
- JavaScript — небольшое клиентское поведение интерфейса;
- Bootstrap 5.3 (через CDN) — базовая вёрстка;
- SQLite и модуль `sqlite3` — база данных и SQL-запросы (ПР7);
- Django ORM — модели, миграции и запросы к базе данных (ПР9);
- Django Admin — административная панель (ПР10);
- Django Debug Toolbar — анализ SQL-запросов страниц (ПР10);
- Django Forms и Pillow — серверная проверка форм и изображений (ПР11);
- Unidecode — транслитерация названий игр для адресов страниц (ПР10);
- JSON — исходные данные и хранилище консольной версии;
- pytest — автоматизированные тесты;
- flake8 — проверка качества кода.

## Целевая аудитория
Любители настольных игр, которые хотят вести учёт игр в своей коллекции, оставлять оценки и отзывы, а также находить игры по категориям перед покупкой или игровым вечером.

## Предметная область
Предметная область — каталогизация настольных игр и пользовательских отзывов. Каждая игра относится к одной категории и может получать отзывы с числовыми оценками от пользователей.

## Модели Django ORM (ПР9)

| Модель | Приложение | Поля | Связи |
|---|---|---|---|
| `Category` | `catalog` | `name` (CharField, unique), `description` (TextField, blank) | — |
| `Game` | `catalog` | `title` (CharField), `slug` (SlugField, unique, ПР10), `release_year` (PositiveSmallIntegerField) | `category` → `Category`, `on_delete=PROTECT`, `related_name="games"` |
| `User` | `members` | `name` (CharField) | — |
| `Review` | `ratings` | `score` (PositiveSmallIntegerField, 0–10, `CheckConstraint`), `comment` (TextField, blank), `status` (TextChoices, ПР10), `is_positive` (GeneratedField, ПР10) | `game` → `Game`, `CASCADE`, `related_name="reviews"`; `user` → `User`, `PROTECT`, `related_name="reviews"` |

Первичные ключи `id` создаются Django автоматически (`BigAutoField`). Все связи — «многие к одному»
(`ForeignKey`), внешние ключи хранятся в столбцах `category_id`, `game_id`, `user_id`.

Выбор `on_delete`:
- категорию с играми удалить нельзя (`PROTECT`), сначала нужно перенести игры;
- отзыв без игры не имеет смысла, поэтому удаление игры удаляет её отзывы (`CASCADE`);
- пользователя с отзывами удалить нельзя (`PROTECT`) — история оценок сохраняется.

Собственные наборы запросов: `Game.objects.with_rating()` добавляет число отзывов и среднюю оценку,
`Review.objects.with_names()` — название игры и имя автора. Модель `User` — пользователь предметной
области, а не встроенная модель аутентификации Django; приложение названо `members`, чтобы не
конфликтовать с модулем `users.py` из ПР3.

## Административная панель и ORM (ПР10)

### Вход в административную панель
```powershell
python manage.py createsuperuser   # учётная запись Django, не members.User каталога
python manage.py runserver         # затем открыть http://127.0.0.1:8000/admin/
```
Названия приложений (`AppConfig.verbose_name`), моделей (`Meta.verbose_name`) и полей
(`verbose_name`, `help_text`) заданы на русском языке, `LANGUAGE_CODE = "ru-RU"`. Заголовки панели
заданы в `boardgames/urls.py` (`admin.site.site_header` и др.).

### Настройки `ModelAdmin`
| Модель | Столбцы и ссылки | Поиск | Фильтры | Прочее |
|---|---|---|---|---|
| `Category` | `id`, `name`, число игр (`annotate`), описание | `name`, `description` | — | inline игр категории (`GameInline`) |
| `Game` | `id`, `title`, категория, год, число отзывов, средняя оценка, ссылка на сайт | `title`, `category__name` | категория, год | `list_editable = ("release_year",)`, `list_select_related`, `readonly_fields` (`id`, `slug`), inline отзывов, `view_on_site` |
| `User` (`members`) | `id`, `name`, число отзывов | `name` | — | inline отзывов пользователя |
| `Review` | `id`, игра, категория игры, пользователь, оценка, «положительный», статус | `comment`, `game__title`, `user__name` | статус, положительный, оценка, категория | `autocomplete_fields`, `list_select_related`, действия «Скрыть / Опубликовать выбранные отзывы» |

Во всех списках заданы `ordering` и `list_per_page = 20`. Удаление через inline отключено
(`can_delete = False`): отзыв скрывается сменой статуса, а не удаляется. Права проверены на группе
«Модераторы каталога» (просмотр, добавление и изменение игр без `delete_game`): кнопка удаления
недоступна, адрес удаления возвращает 403. Администрирование не заменяет бизнес-правила модели:
ограничение оценки 0–10 проверяет `CheckConstraint` базы данных.

Встроенные `LIKE` и `LOWER()` SQLite меняют регистр только латиницы, поэтому в `catalog/apps.py`
для каждого соединения регистрируются их Python-версии: поиск «кар» в админ-панели находит «Каркассон».

### Статус отзыва и менеджер
`Review.Status(TextChoices)`: `published` («Опубликован»), `pending` («На модерации»),
`hidden` («Скрыт»). На сайте, в рейтинге игр и в статистике оценок учитываются только опубликованные
отзывы; скрытые записи остаются в базе. Менеджер `ReviewManager` построен через
`Manager.from_queryset(ReviewQuerySet)`:

```python
Review.objects.published()          # только опубликованные
Review.objects.pending()            # на модерации
Review.objects.hidden()             # скрытые
Review.objects.published().for_game(game)
game.reviews.published()            # методы доступны и через related_name
review.hide(); review.publish()     # смена статуса без удаления записи
```
`Review.objects.all()` по-прежнему возвращает все отзывы. Миграции: `0002_review_status` (поле),
`0003_set_review_statuses` (миграция данных `RunPython`: существующим отзывам — `published`).

### Вычисляемое поле, slug и контекстный процессор
- `Review.is_positive` — `GeneratedField` (`score >= 7`, `db_persist=True`): значение вычисляет SQLite.
- `Game.slug` — латинский идентификатор вида `karkasson-1` (Unidecode + `slugify()` + `id`);
  создаётся в `Game.save()` и не меняется при переименовании. Миграции: `0003_game_slug` (поле без
  уникальности) → `0004_populate_game_slugs` (заполнение) → `0005_alter_game_slug` (`unique=True`).
- `Game.get_absolute_url()` строит адрес через `reverse("catalog:detail", kwargs={"slug": ...})`;
  используется в шаблонах, в `redirect()` и в ссылке «Смотреть на сайте» админ-панели.
- `catalog.context_processors.catalog_context` передаёт во все шаблоны `site_name` и `games_count`
  (заголовок, навигация «Игры (8)», подвал).

### Django Debug Toolbar
Подключена в `settings.py` (`INSTALLED_APPS`, `DebugToolbarMiddleware`, `INTERNAL_IPS = ["127.0.0.1"]`)
и в `urls.py` при `DEBUG = True`. Панель видна при открытии сайта по адресу `http://127.0.0.1:8000/`.
Результаты анализа: список игр — 2 запроса (игры с категорией и рейтингом одним `JOIN`/`GROUP BY` и
подсчёт игр контекстного процессора); список отзывов — 5 запросов (подсчёт для пагинации, подсчёт игр,
два справочника фильтров и одна страница с `LIMIT 5`); отзыв — 2 запроса (`select_related` объединяет
отзыв, игру, категорию и пользователя). Запросов на каждую строку (N+1) нет.

## Классы предметной области ПР3 (пакет `models/`)

### Category — категория
Атрибуты: `id`, `name`, `description`. Метод `__str__()`.

### Game — игра
Атрибуты: `id`, `title`, `category` (объект `Category`), `release_year`.
Методы: `average_rating()` — средняя оценка по отзывам, `rating_label()` — текстовая метка качества,
`card()` — текстовая карточка для консоли, `__str__()`.

### User — пользователь
Атрибуты: `id`, `name`. Метод `__str__()`.

### Review — отзыв (связующая сущность)
Атрибуты: `id`, `game` (объект `Game`), `user` (объект `User`), `score` (0–10), `comment`. Метод `__str__()`.

## Страницы веб-интерфейса

| URL | Страница | View-функция |
|---|---|---|
| `/` | главная: описание каталога, статистика и навигация | `homepage.views.index()` |
| `/games/?sort=…` | список игр с категорией, числом отзывов и средней оценкой; сортировка | `catalog.views.games()` |
| `/games/search/` | подбор игр: название или категория, категория, год, минимальная оценка | `catalog.views.game_search()` |
| `/games/new/` | добавление игры с необязательным изображением | `catalog.views.game_create()` |
| `/games/<slug:slug>/` | карточка игры и её опубликованные отзывы, например `/games/karkasson-1/` | `catalog.views.game_detail()` |
| `/games/<int:game_id>/` | старый адрес: перенаправление 301 на адрес со slug | `catalog.views.game_redirect()` |
| `/reviews/?q=…&category=…&user=…&min_score=…&with_comment=1&sort=…&page=…` | опубликованные отзывы: поиск, фильтры, сортировка, по 5 на странице | `ratings.views.reviews()` |
| `/reviews/statistics/` | статистика: отзывы по статусам, агрегаты, группировки, популярные игры | `ratings.views.statistics()` |
| `/reviews/<int:review_id>/` | отзыв: игра, категория, пользователь, оценка, комментарий | `ratings.views.review_detail()` |
| `/reviews/new/` | создание и публикация отзыва | `ratings.views.review_create()` |
| `/reviews/<int:review_id>/edit/` | редактирование опубликованного отзыва | `ratings.views.review_edit()` |
| `/reviews/<int:review_id>/hide/` | скрытие отзыва через POST | `ratings.views.review_hide()` |
| `/admin/` | административная панель Django | `django.contrib.admin` |
| `/__debug__/` | служебные адреса Django Debug Toolbar (только при `DEBUG = True`) | `debug_toolbar` |
| любой другой адрес | собственная страница 404 | `homepage.views.page_not_found()` |

Если игра или отзыв с указанным идентификатором не найдены, `get_object_or_404()` возвращает
код статуса 404. Собственная страница 404 (`homepage/404.html`) подключена через `handler404` в `boardgames/urls.py`
и видна при `DEBUG = False`.

Генерация HTML непосредственно в Python-коде веб-представлений не используется: функция `page()`
из ПР5 удалена. Представления только загружают данные, готовят словарь контекста и вызывают
`render(request, "<шаблон>", context)`.

## Django Template Language (ПР6)

### Базовый шаблон и наследование
Общий шаблон `templates/base.html` содержит объявление документа, `<head>`, подключение Bootstrap,
собственного CSS и JavaScript, навигацию, основной контейнер и подвал. Дочерние шаблоны начинаются
с `{% extends "base.html" %}` и переопределяют блоки `{% block title %}` и `{% block content %}`.

### Включаемые шаблоны
| Шаблон | Назначение | Где подключается |
|---|---|---|
| `templates/includes/navigation.html` | навигация с логотипом | `base.html` |
| `templates/includes/score_badge.html` | бейдж оценки, цвет выбирается через `{% if %}/{% elif %}` | карточка игры, отзывы |
| `catalog/includes/game_card.html` | карточка одной игры | `game_list.html` |
| `ratings/includes/review_item.html` | строка одного отзыва | `review_list.html`, `game_detail.html` |

Данные во включаемый шаблон передаются из внешнего цикла или через `with`:
`{% include "includes/score_badge.html" with score=review.score %}`.

### Контекст, циклы и условия
Представления передают данные через словарь контекста, например `{"reviews": reviews_list}`.
Списки выводятся циклом `{% for ... %}`, пустые коллекции обрабатываются `{% empty %}`.
Условия `{% if %}` используются для страниц «не найдено», цвета оценки и пустых значений.
Расчёты (средняя оценка, текстовая метка рейтинга, сортировка) остаются в Python-коде.

### Фильтры шаблонов
- `{{ game_rows|length }}`, `{{ reviews|length }}` — количество элементов;
- `{{ game.title|default:"Без названия" }}` — значение по умолчанию;
- `{{ review.comment|truncatechars:40 }}` — сокращение комментария в списке;
- `{{ score|floatformat:"-1" }}` — вывод оценки (8,5 или 9);
- `{{ category.description|lower }}` — описание категории на главной.

### Именованные URL и пространства имён
| Пространство имён | Маршрут | Адрес |
|---|---|---|
| `homepage` | `homepage:index` | `/` |
| `catalog` | `catalog:list`, `catalog:detail` | `/games/`, `/games/<slug:slug>/` |
| `ratings` | `ratings:list`, `ratings:detail` | `/reviews/`, `/reviews/<int:review_id>/` |

Ссылки в шаблонах формируются тегом `{% url %}`, а на карточку игры — методом модели
`{{ game.get_absolute_url }}` (ПР10); жёстко заданные адреса не используются.

### Статические файлы
Каталог `homepage/static/homepage/`: `css/style.css` (собственные стили карточек, бейджей,
навигации и подвала), `js/main.js` (текущий год в подвале и подсветка активного пункта меню),
`img/logo.png` (логотип-кубик). В `base.html` используются `{% load static %}` и
`{% static 'homepage/css/style.css' %}`. Проверка: `python manage.py findstatic homepage/img/logo.png`.

## Django ORM (ПР9)

### Стратегия перехода
Выбран вариант «таблицы, управляемые Django, и перенос данных». База ПР7 `data/board_games.sqlite`
сохранена без изменений как источник данных; Django работает с базой `db.sqlite3`
(`DATABASES` в `boardgames/settings.py`), таблицы в ней создаются миграциями:
`catalog/migrations/0001_initial.py`, `members/migrations/0001_initial.py`,
`ratings/migrations/0001_initial.py`. Файл `db.sqlite3` не хранится в репозитории.

### Перенос данных
- `db/inspect_source_db.py` — инспекция исходной базы (только чтение): таблицы, столбцы, число
  записей, проверка ссылок внешних ключей;
- `db/import_sqlite_to_orm.py` — перенос в порядке зависимостей (категории → игры → пользователи →
  отзывы) через `update_or_create(pk=…)` внутри `transaction.atomic()`; идентификаторы сохраняются,
  повторный запуск не создаёт дубликатов. Перенесено 5 категорий, 8 игр, 4 пользователя, 12 отзывов;
- `fixtures/board_games.json` — те же данные, выгруженные `dumpdata`; используются тестами и для
  наполнения базы командой `python manage.py loaddata board_games`.

### ORM-запросы проекта

| Вид | Где | Выражение |
|---|---|---|
| набор объектов | подбор игры, отзывы | `Category.objects.order_by("name")`, `User.objects.order_by("name")` |
| один объект | карточка игры, отзыв | `get_object_or_404(Game.objects.select_related("category"), pk=game_id)` |
| связи + `select_related` | отзыв | `Review.objects.select_related("game__category", "user")` |
| обратная связь | карточка игры | `game.reviews.with_names()` |
| фильтр по одному условию | отзывы | `filter(user_id=user_id)` |
| несколько условий | подбор игры | `filter(category_id=…)`, `filter(release_year__gte=…)`, `filter(average_rating__gte=…)` (HAVING) |
| поле связанной модели | отзывы | `filter(game__category_id=category_id)` |
| `exclude()` | отзывы, статистика | `exclude(comment="")`, `Game.objects.exclude(pk__in=Review.objects.values("game_id"))` |
| поиск по строковому полю | подбор игры | `annotate(title_lower=Lower("title")).filter(title_lower__contains=q)` |
| поиск по нескольким полям | отзывы, подбор | `Q(comment_lower__contains=q) \| Q(game_lower__contains=q) \| Q(user_lower__contains=q)` |
| сортировка по одному/нескольким/связанному полю | игры, отзывы | словари `GAME_SORT_FIELDS`, `REVIEW_SORT_FIELDS`: `("-score", "id")`, `("game__title", "id")`, `("category__name", "title")` |
| `annotate()` + `F()` + `values()` | отзывы | `with_names()` → `game_title=F("game__title")`, `values("id", "score", …)` |
| `annotate()` + `Count`/`Avg` | игры, главная, статистика | `with_rating()`, `Category.objects.annotate(games_count=Count("games"))` |
| `aggregate()` | статистика, карточка игры | `Review.objects.aggregate(Count, Avg, Min, Max)` |
| срез (`LIMIT`) | статистика | `order_by("-average_rating", "title")[:3]` |
| `count()` | главная, статистика | `Game.objects.count()` |
| `Paginator` | отзывы | `Paginator(reviews_data, 5).get_page(page)`, ссылки `{% querystring page=… %}` |

Параметр `sort` проверяется по словарю допустимых значений, неизвестное значение заменяется
сортировкой по умолчанию; номера категорий и пользователей принимаются только из цифр;
некорректная оценка выводит сообщение об ошибке; некорректный номер страницы открывает первую.
Встроенные `LOWER()` и `LIKE` SQLite не меняют регистр кириллицы, поэтому `catalog/apps.py`
при создании соединения регистрирует Python-версию `LOWER()` (сигнал `connection_created`),
и поиск выполняется через `Lower()`.

### Что изменилось по сравнению с ПР7

| Аспект | ПР7 | ПР9 |
|---|---|---|
| описание структуры | `sql/schema.sql` | модели в `models.py` |
| изменение структуры | правка схемы вручную | миграции Django |
| подключение | `sqlite3.connect()` | менеджер `objects` |
| получение данных | SQL из `sql/queries.sql` | методы QuerySet |
| связанные данные | `JOIN` | `select_related()`, `F("game__title")`, обратные связи |
| результат | `sqlite3.Row` | объекты моделей и словари `values()` |

Файлы SQL-слоя ПР7 (`sql/`, `db/database.py`, `db/import_json.py`) сохранены как предыдущая
реализация и проверяются pytest-тестами, но представления их больше не используют.

## База данных SQLite (ПР7)

Слой ПР7 работает с файлом `data/board_games.sqlite`. Путь задаётся в
`db/database.py` от каталога проекта, поэтому база одна и та же при запуске из любого каталога.

### Структура таблиц

**categories** — категории игр

| Поле | Тип | Назначение |
|---|---|---|
| `id` | INTEGER | первичный ключ |
| `name` | TEXT, NOT NULL, UNIQUE | название категории |
| `description` | TEXT, NOT NULL, DEFAULT '' | описание |

**games** — игры

| Поле | Тип | Назначение |
|---|---|---|
| `id` | INTEGER | первичный ключ |
| `title` | TEXT, NOT NULL | название |
| `category_id` | INTEGER, NOT NULL | внешний ключ → `categories.id` |
| `release_year` | INTEGER, NOT NULL | год выпуска |

**users** — пользователи

| Поле | Тип | Назначение |
|---|---|---|
| `id` | INTEGER | первичный ключ |
| `name` | TEXT, NOT NULL | имя |

**reviews** — отзывы (связующая таблица игр и пользователей)

| Поле | Тип | Назначение |
|---|---|---|
| `id` | INTEGER | первичный ключ |
| `game_id` | INTEGER, NOT NULL | внешний ключ → `games.id` |
| `user_id` | INTEGER, NOT NULL | внешний ключ → `users.id` |
| `score` | INTEGER, NOT NULL, CHECK 0–10 | оценка |
| `comment` | TEXT, NOT NULL, DEFAULT '' | комментарий |

Связи: одна категория — много игр; одна игра и один пользователь — много отзывов.

```text
categories.id ──< games.category_id
games.id      ──< reviews.game_id
users.id      ──< reviews.user_id
```

### Файлы слоя базы данных
- `sql/schema.sql` — команды `CREATE TABLE IF NOT EXISTS` (повторный запуск не вызывает ошибку);
- `sql/queries.sql` — 23 проверенных SQL-запроса проекта с комментариями;
- `db/database.py` — `get_connection()` (включает `PRAGMA foreign_keys = ON`), `create_schema()`,
  `fetch_all()` / `fetch_one()` (устанавливают `conn.row_factory = sqlite3.Row`, поэтому в шаблонах
  доступны поля по имени: `{{ game.title }}`);
- `db/import_json.py` — перенос JSON → SQLite через `executemany()` с параметрами `?`; таблицы
  очищаются перед импортом, данные загружаются в порядке внешних ключей
  (categories → games → users → reviews), ошибка откатывает транзакцию `rollback()`;
- `db/testing.py` — временная база для тестов.

### Создание базы и перенос данных

```powershell
python -c "import sqlite3; sqlite3.connect('data/board_games.sqlite').close()"
python -c "import sqlite3; conn=sqlite3.connect('data/board_games.sqlite'); conn.executescript(open('sql/schema.sql', encoding='utf-8').read()); conn.close()"
python -m db.import_json
```

Команда `python -m db.import_json` сама выполняет схему, поэтому для пересоздания базы достаточно её одной.

### SQL-запросы (`sql/queries.sql`)

| Вид | Запросы |
|---|---|
| выборка списков | 1 — категории, 2 — пользователи |
| фильтрация `WHERE` | 3 — игры с года, 4 — игры категории, 5 — поиск `LIKE`, 6 — высокие оценки, 7 — отзывы без комментария |
| соединение `JOIN` | 8 — все отзывы с игрой и автором, 9 — карточка игры с категорией, 10 — отзывы игры, 11 — отзыв с игрой, категорией и автором |
| агрегатные функции | 12 — `COUNT`, `AVG`, `MIN`, `MAX` по каталогу, 13 — средняя оценка игры, 14 — число высоких оценок |
| `GROUP BY` / `HAVING` | 15 — список игр со средней оценкой, 16 — игры по категориям, 17 — статистика категорий, 18 — активность пользователей, 19 — популярные игры (`HAVING`) |
| сортировка и подзапрос | 20 — топ-3 (`LIMIT`), 21 — страница списка (`LIMIT … OFFSET`), 22 — игры без отзывов (`NOT IN`) |
| подбор игры | 23 — несколько условий `WHERE` + `HAVING` |

Значения от пользователя передаются в запросы только параметрами `?`, например
`fetch_one(GAME_SQL, [game_id])`; f-строки для подстановки значений не используются.
Встроенные `LOWER()` и `LIKE` SQLite не меняют регистр кириллицы, поэтому для поиска по названию
`get_connection()` регистрирует функцию `casefold()`.

## Основные операции

### Перенесено в SQL (ПР7)
Операции, которые в ПР5–ПР6 выполнялись в Python над списками объектов, в веб-интерфейсе
заменены SQL-запросами:

| Python (ПР2–ПР6) | SQL (ПР7) |
|---|---|
| `load_catalog()` — загрузка всего JSON | `SELECT` только нужных полей |
| `find_game_by_id()`, `find_review_by_id()` | `WHERE games.id = ?` |
| `find_games()` — поиск по названию | `WHERE casefold(title) LIKE ?` |
| `sort_games()` | `ORDER BY` |
| `reviews_for_game()` | `JOIN` + `WHERE reviews.game_id = ?` |
| `Game.average_rating()` | `AVG()` + `GROUP BY` |

Функция `rating_label()` (метка «Отлично», «Хорошо»…) вынесена в `models/game.py` и используется
и методом `Game.rating_label()`, и страницей игры.
Функции ПР2–ПР6 сохранены и используются консольной версией.

### Отложено до следующих работ
Эти операции реализованы в ПР2–ПР3 и работают в консольной версии. В веб-интерфейсе они появятся, когда будут добавлены формы и POST-запросы
(поиск по названию и фильтрация по категории уже доступны на странице `/games/search/` через SQL):
- добавление игры, категории, пользователя (`add_game()`, `add_category()`, `add_user()`);
- создание отзыва (`create_review()`);
- сохранение данных (`save_catalog()`).

## Хранение данных
Веб-интерфейс работает с базой Django `db.sqlite3` через ORM (см. раздел «Django ORM»);
`data/board_games.sqlite` — исходная база ПР7 для переноса данных.

JSON-файлы `data/categories.json`, `data/games.json`, `data/users.json`, `data/ratings.json`
сохранены как исходные данные для импорта и хранилище консольной версии. При загрузке они
преобразуются в объекты `Category`, `Game`, `User`, `Review`; связи в JSON хранятся как
`category_id`, `game_id`, `user_id` и при загрузке восстанавливаются в ссылки на объекты.

## Структура проекта

```text
board_game_catalog/
├── README.md
├── requirements.txt
├── manage.py              # управление Django-проектом
├── db.sqlite3             # база Django (создаётся migrate, не в Git)
├── main.py                # консольная версия (ПР3)
├── storage.py             # JSON-загрузка и сохранение
├── categories.py          # операции с категориями
├── games.py               # поиск, сортировка, поиск игры по ID
├── users.py               # операции с пользователями
├── reviews.py             # создание отзывов, поиск отзыва по ID
│
├── boardgames/            # пакет конфигурации Django-проекта
│   ├── __init__.py
│   ├── settings.py
│   ├── urls.py
│   ├── asgi.py
│   └── wsgi.py
│
├── db/                    # скрипты работы с базами данных
│   ├── __init__.py
│   ├── database.py        # SQL-слой ПР7: подключение, схема, fetch_all/fetch_one
│   ├── import_json.py     # перенос JSON → SQLite (ПР7)
│   ├── testing.py         # временная база для тестов SQL-слоя
│   ├── inspect_source_db.py    # инспекция исходной базы (ПР9)
│   └── import_sqlite_to_orm.py # перенос данных в модели ORM (ПР9)
│
├── fixtures/
│   └── board_games.json   # данные каталога для loaddata и тестов (ПР9)
│
├── sql/                   # SQL-файлы (ПР7)
│   ├── schema.sql         # создание таблиц
│   └── queries.sql        # запросы проекта
│
├── templates/             # шаблоны уровня проекта (ПР6)
│   ├── base.html
│   └── includes/
│       ├── navigation.html
│       └── score_badge.html
│
├── homepage/              # Django-приложение: главная страница, 404, static
│   ├── static/homepage/
│   │   ├── css/style.css
│   │   ├── js/main.js
│   │   └── img/logo.png
│   ├── templates/homepage/
│   │   ├── index.html
│   │   └── 404.html
│   ├── migrations/
│   ├── __init__.py
│   ├── admin.py
│   ├── apps.py
│   ├── models.py
│   ├── tests.py
│   ├── urls.py
│   └── views.py
│
├── catalog/               # Django-приложение: игры (/games/)
│   ├── models.py          # Category, Game (ПР9), slug и get_absolute_url (ПР10)
│   ├── admin.py           # CategoryAdmin, GameAdmin, inline-формы (ПР10)
│   ├── context_processors.py  # site_name и games_count для шаблонов (ПР10)
│   ├── migrations/        # 0001–0005
│   ├── templates/catalog/
│   │   ├── game_list.html
│   │   ├── game_search.html
│   │   ├── game_detail.html
│   │   └── includes/game_card.html
│   └── ... (та же структура)
│
├── members/               # Django-приложение: пользователи каталога (ПР9)
│   ├── models.py          # User
│   ├── admin.py           # UserAdmin с inline отзывов (ПР10)
│   └── migrations/0001_initial.py
│
├── ratings/               # Django-приложение: отзывы (/reviews/)
│   ├── models.py          # Review (ПР9), статус, менеджер, is_positive (ПР10)
│   ├── admin.py           # ReviewAdmin: фильтры, действия (ПР10)
│   ├── migrations/        # 0001–0004
│   ├── templates/ratings/
│   │   ├── review_list.html
│   │   ├── review_detail.html
│   │   ├── statistics.html
│   │   └── includes/review_item.html
│   └── ... (та же структура)
│
├── models/                # классы предметной области (ПР3)
│   ├── __init__.py
│   ├── category.py
│   ├── game.py
│   ├── user.py
│   └── review.py
│
├── data/                  # JSON-данные и исходная база ПР7 board_games.sqlite
└── tests/                 # pytest-тесты классов, функций ПР3 и слоя БД
```

## Назначение модулей

### `boardgames/`
Пакет настроек Django-проекта: `settings.py` — настройки (приложения, язык `ru-RU`, часовой пояс
`Europe/Moscow`), `urls.py` — маршрутизация верхнего уровня и `handler404`, `asgi.py`/`wsgi.py` — точки
взаимодействия с сервером.

### `homepage/`
Главная страница: view-функции `index()` и `page_not_found()`, шаблоны `index.html` и `404.html`,
а также общие static-файлы проекта (CSS, JavaScript, логотип).

### `catalog/`
Раздел игр: view-функции `games()`, `game_detail()` и `game_search()`, маршруты подключены с префиксом `games/`.
Приложение названо `catalog`, а не `games`, чтобы не конфликтовать с модулем `games.py` из ПР3.

### `ratings/`
Раздел отзывов и статистики: view-функции `reviews()`, `review_detail()` и `statistics()`, маршруты подключены с префиксом `reviews/`.
Название `ratings` выбрано, чтобы не конфликтовать с модулем `reviews.py` из ПР3 (и совпадает с `data/ratings.json`).

### `members/`
Пользователи каталога (авторы отзывов): модель `User`. Название `members` выбрано, чтобы не
конфликтовать с модулем `users.py` из ПР3.

## Запуск приложения

```powershell
git clone https://github.com/m8x3a2/board_game_catalog.git
cd board_game_catalog
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate               # создать таблицы моделей в db.sqlite3
python db/import_sqlite_to_orm.py      # перенести данные из data/board_games.sqlite
# или: python manage.py loaddata board_games
python manage.py createsuperuser       # учётная запись для /admin/
python manage.py runserver
```

После запуска открыть в браузере адрес `http://127.0.0.1:8000/`.

Консольная версия (сохранена):

```powershell
python main.py
```

## Тестирование

```powershell
pytest -v                  # тесты классов, функций ПР3 и слоя БД: схема, импорт, внешние ключи, queries.sql
python manage.py test      # тесты моделей, страниц и админ-панели: связи, CRUD, on_delete, фильтры, пагинация, 404,
                           # статусы и менеджер отзывов, GeneratedField, slug, контекстный процессор, права
```

## Проверка качества кода

```powershell
flake8 . --extend-exclude=venv
python manage.py check
python manage.py makemigrations --check
python manage.py showmigrations catalog members ratings
```

## Зависимости
- `Django==5.2.*` — веб-фреймворк;
- `django-debug-toolbar` — панель отладки и анализ SQL-запросов;
- `Unidecode` — транслитерация названий игр в slug;
- `Pillow` — проверка содержимого изображений в Django ImageField;
- `pytest` — автоматизированные тесты;
- `flake8` — проверка качества кода.

## Текущее состояние и план развития

Реализовано (ПР5):
- Django-проект `boardgames` и три Django-приложения (`homepage`, `catalog`, `ratings`);
- маршрутизация URL двух уровней с динамическими адресами `<int:...>`;
- view-функции и страницы, навигация между ними;
- отображение данных предметной области ПР3 (игры, категории, отзывы, пользователи);
- обработка несуществующих объектов (код 404) и собственная страница 404;
- оформление Bootstrap 5.3.

Реализовано (ПР6):
- перевод всех страниц на шаблоны Django и удаление функции `page()`;
- базовый шаблон `base.html`, наследование `{% extends %}` и блоки `{% block %}`;
- включаемые шаблоны `{% include %}` (навигация, карточка игры, отзыв, бейдж оценки);
- передача данных через контекст, циклы `{% for %}`/`{% empty %}` и условия `{% if %}`;
- пространства имён `app_name` и ссылки `{% url %}`;
- фильтры шаблонов;
- собственные static-файлы: CSS, JavaScript, изображение.

Реализовано (ПР7):
- спроектированы таблицы `categories`, `games`, `users`, `reviews` с первичными и внешними ключами;
- создана база данных `data/board_games.sqlite`, таблицы созданы с помощью `sql/schema.sql`;
- данные перенесены из JSON скриптом `db/import_json.py`;
- 23 SQL-запроса сохранены в `sql/queries.sql`;
- Django-представления получают данные из SQLite (`sqlite3.Row`, параметры `?`);
- страницы игр, отзывов, подбора игры и статистики работают с базой данных;
- в навигацию добавлен раздел «Статистика», на странице игр — ссылка «Подобрать игру».

## Текущий этап разработки (ПР9)

Слой доступа к данным переведён на Django ORM:
- описаны модели `Category`, `Game` (`catalog`), `User` (`members`), `Review` (`ratings`) со связями
  `ForeignKey`, параметрами `on_delete` и `related_name`, ограничением оценки 0–10;
- созданы и применены миграции, данные перенесены из базы ПР7 без потери связей, подготовлен fixture;
- все представления получают данные через ORM: `select_related()`, `annotate()`, `aggregate()`,
  `F()`, `Q()`, `values()`, `exclude()`, срезы и `get_object_or_404()`;
- список игр — сортировка; список отзывов — поиск по нескольким полям, фильтры по категории игры,
  пользователю, оценке и наличию комментария, сортировка и пагинация с сохранением параметров;
- модели зарегистрированы в админ-панели.

## Текущий этап разработки (ПР10)

- административная панель: `ModelAdmin` для всех моделей (столбцы, ссылки, поиск по связанным полям,
  фильтры, сортировка, `list_per_page`, `list_editable`, `readonly_fields`, inline-формы, вычисляемые
  столбцы с `annotate()`, `list_select_related`, `autocomplete_fields`, массовые действия, `view_on_site`),
  проверка прав на группе без права удаления;
- статус отзыва `TextChoices` с миграцией данных и менеджер `published()/pending()/hidden()/for_game()`;
  скрытые отзывы не влияют на рейтинг, список, карточку и статистику;
- `GeneratedField` `Review.is_positive`, `help_text` у полей, slug и `get_absolute_url()` у `Game`,
  перенаправление старых адресов `/games/<id>/`;
- контекстный процессор `catalog_context`, Django Debug Toolbar и анализ SQL-запросов;
- поиск в админ-панели без учёта регистра кириллицы (`LIKE` для SQLite).

## Формы Django (ПР11)

- На странице «Отзывы» `ReviewFilterForm` проверяет GET-параметры поиска, категории, автора,
  минимальной оценки, наличия комментария и сортировки. Фильтры применяются после
  `is_valid()` к опубликованным отзывам. При ошибке форма показывает сообщение и
  исходный список. Ссылки пагинации сохраняют параметры.
- Войдите через «Войти» под учётной записью Django с правами `ratings.add_review`,
  `ratings.change_review` или `catalog.add_game` для соответствующих действий.
  Для публикации свяжите учётную запись с автором по инструкции в разделе ПР13.
- `ReviewForm` создаёт и редактирует отзывы. Оценка должна быть целым числом от 0 до 10,
  комментарий необязателен и ограничен 1000 символами. Форма проверяет, что у автора
  нет другого опубликованного отзыва об этой игре. При редактировании текущая
  запись исключается из проверки. После скрытия можно создать новый отзыв той же пары.
- Все изменения выполняются через POST с CSRF-токеном. Скрытие меняет статус на
  `hidden`. Запись сохраняется в БД и доступна в админ-панели, а публичный список
  и рейтинг игры перестают её учитывать.
- `GameForm` принимает необязательное изображение (до 5 МБ) и проверяет год выпуска.
  Примените `python manage.py migrate` для добавления поля `Game.image`.
  Файлы сохраняются в `media/games/` и отображаются в карточке игры.
  При локальном запуске Django отдаёт их через `/media/` при `DEBUG=True`.
  Изображения существующих игр можно загружать и заменять в админ-панели.

## Классовые представления Django (ПР13)

- `HomeView` (`TemplateView`) выводит главную страницу со счётчиками и категориями.
  `GameDetailView` и `ReviewDetailView` (`DetailView`) получают игру по slug и опубликованный
  отзыв по идентификатору. Имена маршрутов и адреса страниц сохранены.
- `ReviewListView` (`ListView`) выводит по пять отзывов. Действующие GET-фильтры и
  сортировка сохраняются в ссылках пагинации через `{% querystring %}`.
  Список показывает общее число найденных отзывов. При пустой выборке выводится
  сообщение, при некорректном номере открывается первая или последняя страница.
- `DataMixin` задаёт размер страницы списка и передаёт заголовки в базовый шаблон.
  Для карточек заголовок формируется из названия игры или номера отзыва.
- `ReviewCreateView` и `ReviewUpdateView` используют общую `ReviewForm`.
  Выполните `python manage.py migrate`. Затем в Django Admin откройте
  «Пользователи» приложения «Пользователи каталога» и укажите «Учётная запись Django»
  в профиле автора. Для нового отзыва сервер берёт автора из этой связи.
  При редактировании автор записи сохраняется. Права на добавление, изменение
  и скрытие отзывов проверяются по-прежнему.

Планируется:
- регистрация пользователей;
- разработка API, контейнеризация, CI/CD.
