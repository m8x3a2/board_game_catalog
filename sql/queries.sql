-- ==========================================
-- Каталог настольных игр: SQL-запросы проекта
-- База: data/board_games.sqlite
-- Проверка: sqlite3 data/board_games.sqlite
-- Конкретные значения (год, оценка, id, текст поиска) приведены для
-- проверки в SQLite CLI; в Django они передаются параметрами ?.
-- ==========================================


-- ------------------------------------------
-- 1. Выборка списков
-- ------------------------------------------

-- Запрос 1. Список категорий по названию
-- (главная страница, выпадающий список на странице подбора игр)
SELECT
    id,
    name,
    description
FROM categories
ORDER BY name;

-- Запрос 2. Список пользователей по имени
SELECT
    id,
    name
FROM users
ORDER BY name;


-- ------------------------------------------
-- 2. Фильтрация (WHERE)
-- ------------------------------------------

-- Запрос 3. Игры, выпущенные начиная с заданного года
SELECT
    id,
    title,
    release_year
FROM games
WHERE release_year >= 2008
ORDER BY release_year, title;

-- Запрос 4. Игры одной категории (category_id = 4 – «Вечеринка»)
SELECT
    id,
    title,
    release_year
FROM games
WHERE category_id = 4
ORDER BY title;

-- Запрос 5. Поиск игры по части названия
SELECT
    id,
    title,
    release_year
FROM games
WHERE title LIKE '%Ка%'
ORDER BY title;

-- Запрос 6. Высокие оценки: отзывы с оценкой 9 и выше
SELECT
    id,
    game_id,
    user_id,
    score
FROM reviews
WHERE score >= 9
ORDER BY score DESC, id;

-- Запрос 7. Отзывы без комментария
SELECT
    id,
    game_id,
    user_id,
    score
FROM reviews
WHERE comment = '' OR comment IS NULL;


-- ------------------------------------------
-- 3. Соединение таблиц (JOIN)
-- ------------------------------------------

-- Запрос 8. Все отзывы с названием игры и именем пользователя
-- (страница /reviews/)
SELECT
    reviews.id,
    reviews.score,
    reviews.comment,
    games.id AS game_id,
    games.title AS game_title,
    users.name AS user_name
FROM reviews
JOIN games
    ON reviews.game_id = games.id
JOIN users
    ON reviews.user_id = users.id
ORDER BY reviews.id;

-- Запрос 9. Карточка игры вместе с категорией (страница /games/1/)
SELECT
    games.id,
    games.title,
    games.release_year,
    categories.name AS category_name,
    categories.description AS category_description
FROM games
JOIN categories
    ON games.category_id = categories.id
WHERE games.id = 1;

-- Запрос 10. Отзывы одной игры с именами авторов (страница /games/1/)
SELECT
    reviews.id,
    reviews.score,
    reviews.comment,
    games.id AS game_id,
    games.title AS game_title,
    users.name AS user_name
FROM reviews
JOIN games
    ON reviews.game_id = games.id
JOIN users
    ON reviews.user_id = users.id
WHERE reviews.game_id = 1
ORDER BY reviews.id;

-- Запрос 11. Один отзыв: игра, категория, пользователь (страница /reviews/1/)
SELECT
    reviews.id,
    reviews.score,
    reviews.comment,
    games.id AS game_id,
    games.title AS game_title,
    categories.name AS category_name,
    users.name AS user_name
FROM reviews
JOIN games
    ON reviews.game_id = games.id
JOIN categories
    ON games.category_id = categories.id
JOIN users
    ON reviews.user_id = users.id
WHERE reviews.id = 1;


-- ------------------------------------------
-- 4. Агрегатные функции
-- ------------------------------------------

-- Запрос 12. Общая статистика каталога (главная страница, статистика)
SELECT
    (SELECT COUNT(*) FROM games) AS games_count,
    (SELECT COUNT(*) FROM categories) AS categories_count,
    (SELECT COUNT(*) FROM users) AS users_count,
    COUNT(*) AS reviews_count,
    ROUND(AVG(score), 1) AS average_score,
    MIN(score) AS min_score,
    MAX(score) AS max_score
FROM reviews;

-- Запрос 13. Средняя оценка и число отзывов одной игры (страница /games/1/)
SELECT
    COUNT(id) AS reviews_count,
    COALESCE(ROUND(AVG(score), 1), 0) AS average_rating
FROM reviews
WHERE game_id = 1;

-- Запрос 14. Количество высоких оценок (9 и выше)
SELECT
    COUNT(*) AS high_scores_count
FROM reviews
WHERE score >= 9;


-- ------------------------------------------
-- 5. Группировка (GROUP BY) и фильтрация групп (HAVING)
-- ------------------------------------------

-- Запрос 15. Список игр с категорией, числом отзывов и средней оценкой
-- (страница /games/). LEFT JOIN оставляет игры без отзывов с оценкой 0.
SELECT
    games.id,
    games.title,
    games.release_year,
    categories.name AS category_name,
    COUNT(reviews.id) AS reviews_count,
    COALESCE(ROUND(AVG(reviews.score), 1), 0) AS average_rating
FROM games
JOIN categories
    ON games.category_id = categories.id
LEFT JOIN reviews
    ON reviews.game_id = games.id
GROUP BY games.id, games.title, games.release_year, categories.name
ORDER BY games.title;

-- Запрос 16. Количество игр по категориям (главная страница, статистика).
-- Категория без игр получает 0 благодаря LEFT JOIN.
SELECT
    categories.id,
    categories.name,
    categories.description,
    COUNT(games.id) AS games_count
FROM categories
LEFT JOIN games
    ON games.category_id = categories.id
GROUP BY categories.id, categories.name, categories.description
ORDER BY games_count DESC, categories.name;

-- Запрос 17. Статистика категорий: число игр, отзывов и средняя оценка
-- (страница /reviews/statistics/). COUNT(DISTINCT) не даёт игре с
-- несколькими отзывами посчитаться несколько раз.
SELECT
    categories.name,
    COUNT(DISTINCT games.id) AS games_count,
    COUNT(reviews.id) AS reviews_count,
    ROUND(AVG(reviews.score), 1) AS average_score
FROM categories
LEFT JOIN games
    ON games.category_id = categories.id
LEFT JOIN reviews
    ON reviews.game_id = games.id
GROUP BY categories.id, categories.name
ORDER BY games_count DESC, categories.name;

-- Запрос 18. Активность пользователей: число отзывов и средняя оценка
SELECT
    users.name AS user_name,
    COUNT(reviews.id) AS reviews_count,
    COALESCE(ROUND(AVG(reviews.score), 1), 0) AS average_score
FROM users
LEFT JOIN reviews
    ON reviews.user_id = users.id
GROUP BY users.id, users.name
ORDER BY reviews_count DESC, users.name;

-- Запрос 19. Популярные игры: не менее 2 отзывов и средняя оценка от 8
-- WHERE отбирает строки до группировки, HAVING – готовые группы.
-- В Django пороги 2 и 8 передаются параметрами ? (страница статистики).
SELECT
    games.title,
    COUNT(reviews.id) AS reviews_count,
    ROUND(AVG(reviews.score), 1) AS average_rating
FROM games
JOIN reviews
    ON reviews.game_id = games.id
GROUP BY games.id, games.title
HAVING COUNT(reviews.id) >= 2
    AND AVG(reviews.score) >= 8
ORDER BY average_rating DESC, games.title;

-- Запрос 20. Топ-3 игры по средней оценке (ORDER BY + LIMIT)
SELECT
    games.title,
    ROUND(AVG(reviews.score), 1) AS average_rating
FROM games
JOIN reviews
    ON reviews.game_id = games.id
GROUP BY games.id, games.title
ORDER BY average_rating DESC, games.title
LIMIT 3;

-- Запрос 21. Вторая страница списка игр по 3 записи (LIMIT + OFFSET)
SELECT
    id,
    title
FROM games
ORDER BY title
LIMIT 3 OFFSET 3;

-- Запрос 22. Игры без отзывов (подзапрос NOT IN)
SELECT
    games.id,
    games.title
FROM games
WHERE games.id NOT IN (
    SELECT reviews.game_id
    FROM reviews
)
ORDER BY games.title;

-- Запрос 23. Подбор игр по нескольким условиям (страница /games/search/):
-- часть названия, категория, год выпуска не раньше заданного
-- и средняя оценка не ниже заданной.
-- В Django: casefold(games.title) LIKE '%' || ? || '%',
-- (? = 0 OR games.category_id = ?), release_year >= ?, HAVING ... >= ?
SELECT
    games.id,
    games.title,
    games.release_year,
    categories.name AS category_name,
    COUNT(reviews.id) AS reviews_count,
    COALESCE(ROUND(AVG(reviews.score), 1), 0) AS average_rating
FROM games
JOIN categories
    ON games.category_id = categories.id
LEFT JOIN reviews
    ON reviews.game_id = games.id
WHERE games.title LIKE '%а%'
    AND games.category_id = 1
    AND games.release_year >= 1990
GROUP BY games.id, games.title, games.release_year, categories.name
HAVING COALESCE(AVG(reviews.score), 0) >= 7
ORDER BY average_rating DESC, games.title;
