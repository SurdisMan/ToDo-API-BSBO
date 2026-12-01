-- Четыре задачи из предыдущей части и четыре самостоятельных примера.
INSERT INTO tasks (title, description, is_important, completed, deadline_at)
SELECT seed.title, seed.description, seed.is_important, seed.completed,
       CAST(timezone('Europe/Moscow', now()) AS date) + seed.days_until_deadline
FROM (VALUES
    ('Сдать проект по FastAPI', 'Завершить разработку API и написать документацию', TRUE, FALSE, 3),
    ('Изучить SQLAlchemy', 'Прочитать документацию и попробовать примеры', TRUE, FALSE, 7),
    ('Сходить на лекцию', NULL, FALSE, FALSE, 2),
    ('Посмотреть сериал', 'Новый сезон любимого сериала', FALSE, TRUE, 7),
    ('Проверить облачное подключение', 'Выполнить SELECT 1 из Python', TRUE, FALSE, 3),
    ('Подготовить отчёт по PostgreSQL', 'Описать настройку и результаты', TRUE, FALSE, 7),
    ('Ответить на напоминание', 'Подтвердить время встречи', FALSE, TRUE, 2),
    ('Разобрать закладки', NULL, FALSE, FALSE, 7)
) AS seed (title, description, is_important, completed, days_until_deadline)
WHERE NOT EXISTS (
    SELECT 1 FROM tasks WHERE tasks.title = seed.title
);
