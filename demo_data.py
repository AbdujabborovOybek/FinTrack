"""Тестовые данные для скриншотов. В самой программе не используются."""

import calendar
from datetime import date


def _day(months_back, day):
    """Дата в текущем или прошлом месяце (будущие даты не создаём)."""
    today = date.today()
    if months_back == 0:
        return today.replace(day=min(day, today.day))
    year, month = today.year, today.month - months_back
    if month < 1:
        year, month = year - 1, month + 12
    return date(year, month, min(day, calendar.monthrange(year, month)[1]))


# (месяцев назад, день, тип, сумма, категория, комментарий)
DEMO_ROWS = [
    (1, 3, "income", 3500, "Стипендия", "Стипендия за месяц"),
    (1, 8, "expense", 1850, "Продукты", "Закупка на неделю"),
    (1, 12, "income", 8000, "Подработка", "Репетиторство"),
    (1, 15, "expense", 420, "Транспорт", "Проездной"),
    (1, 20, "expense", 650, "Кафе", "Обед с друзьями"),
    (1, 25, "expense", 3200, "Учебники", "Учебник по алгоритмам"),
    (0, 2, "income", 3500, "Стипендия", "Стипендия за месяц"),
    (0, 3, "expense", 2100, "Продукты", "Супермаркет"),
    (0, 5, "expense", 350, "Связь", "Тариф сотовой связи"),
    (0, 7, "income", 6500, "Подработка", "Верстка сайта"),
    (0, 9, "expense", 480, "Транспорт", "Метро и автобус"),
    (0, 11, "expense", 900, "Развлечения", "Кино и попкорн"),
    (0, 14, "expense", 540, "Кафе", "Кофе и перекус"),
    (0, 18, "expense", 1700, "Продукты", "Овощи и крупы"),
    (0, 21, "expense", 1250, "Учебники", "Канцелярия и распечатки"),
    (0, 25, "expense", 800, "Развлечения", "Боулинг"),
]


def fill_demo(app):
    """Добавляет в приложение пример операций через его обычный метод add_transaction."""
    for months_back, day, kind, amount, category, comment in DEMO_ROWS:
        app.add_transaction(kind, amount, category, _day(months_back, day), comment)
    app.set_kind_filter("Все")
    app.set_month_filter(date.today().strftime("%m.%Y"))
