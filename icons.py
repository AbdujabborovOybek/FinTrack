"""Иконки FinTrack, нарисованные примитивами tk.Canvas, и оформление категорий.

Каждая функция draw_...(canvas, cx, cy, size, color) рисует иконку в квадрате
size x size с центром (cx, cy). Точки задаются на сетке 20x20 (от -10 до 10),
а функция _points() переводит их в координаты холста. Так одна и та же иконка
рисуется и маленькой (в кнопке), и большой (в пустом списке).
"""

import math


def round_rect(canvas, x1, y1, x2, y2, r, **kw):
    """Прямоугольник со скруглёнными углами — многоугольник, у которого каждый
    угол собран из точек четверти окружности радиуса r (шаг 10 градусов)."""
    r = max(0, min(r, (x2 - x1) / 2, (y2 - y1) / 2))
    # центры скруглений и начальный угол дуги: правый верхний, правый нижний,
    # левый нижний, левый верхний (ось y на холсте направлена вниз)
    corners = [(x2 - r, y1 + r, -90), (x2 - r, y2 - r, 0),
               (x1 + r, y2 - r, 90), (x1 + r, y1 + r, 180)]
    points = []
    for cx, cy, start in corners:
        for step in range(10):
            angle = math.radians(start + step * 10)
            points += [cx + r * math.cos(angle), cy + r * math.sin(angle)]
    kw.setdefault("outline", "")
    return canvas.create_polygon(points, **kw)


# ---------- вспомогательные функции для сетки 20x20 ----------
def _points(cx, cy, size, points):
    """Переводит точки сетки 20x20 в координаты холста."""
    unit = size / 20
    result = []
    for x, y in points:
        result += [cx + x * unit, cy + y * unit]
    return result


def _width(size, width):
    """Толщина линии растёт вместе с иконкой."""
    return max(1.0, width * size / 20)


def _line(canvas, cx, cy, size, points, color, width=1.8, smooth=False):
    canvas.create_line(_points(cx, cy, size, points), fill=color, width=_width(size, width),
                       capstyle="round", joinstyle="round", smooth=smooth)


def _shape(canvas, cx, cy, size, points, color, fill="", width=1.8):
    canvas.create_polygon(_points(cx, cy, size, points), outline=color, fill=fill,
                          width=_width(size, width), joinstyle="round")


def _dot(canvas, cx, cy, size, x, y, r, color):
    unit = size / 20
    canvas.create_oval(cx + (x - r) * unit, cy + (y - r) * unit,
                       cx + (x + r) * unit, cy + (y + r) * unit, fill=color, outline="")


def _box(canvas, cx, cy, size, x1, y1, x2, y2, r, color, width=1.8):
    """Скруглённый прямоугольник-контур на сетке 20x20."""
    unit = size / 20
    round_rect(canvas, cx + x1 * unit, cy + y1 * unit, cx + x2 * unit, cy + y2 * unit,
               r * unit, outline=color, fill="", width=_width(size, width))


# ---------- иконки категорий расходов ----------
def draw_cart(canvas, cx, cy, size, color):
    """Продуктовая тележка."""
    _line(canvas, cx, cy, size, [(-9, -7), (-6, -7), (-3.5, 4), (6.5, 4), (8.5, -3.5), (-5.2, -3.5)], color)
    _dot(canvas, cx, cy, size, -2, 7.6, 1.7, color)
    _dot(canvas, cx, cy, size, 5.5, 7.6, 1.7, color)


def draw_bus(canvas, cx, cy, size, color):
    """Автобус спереди."""
    _box(canvas, cx, cy, size, -7, -9, 7, 6, 3, color)
    _line(canvas, cx, cy, size, [(-7, -1), (7, -1)], color)
    _line(canvas, cx, cy, size, [(-3, -6), (3, -6)], color)
    _dot(canvas, cx, cy, size, -3.8, 2.6, 1.3, color)
    _dot(canvas, cx, cy, size, 3.8, 2.6, 1.3, color)
    _line(canvas, cx, cy, size, [(-4.5, 6), (-4.5, 8.8)], color, width=2.6)
    _line(canvas, cx, cy, size, [(4.5, 6), (4.5, 8.8)], color, width=2.6)


def draw_cup(canvas, cx, cy, size, color):
    """Чашка с паром."""
    _shape(canvas, cx, cy, size, [(-8, -2.5), (5.5, -2.5), (4.6, 4.5), (2.6, 8), (-5.1, 8), (-7.1, 4.5)], color)
    unit = size / 20
    canvas.create_arc(cx + 2 * unit, cy - 1.5 * unit, cx + 9.5 * unit, cy + 4.5 * unit,
                      start=-80, extent=160, style="arc", outline=color, width=_width(size, 1.8))
    _line(canvas, cx, cy, size, [(-4, -10), (-2.6, -8), (-4, -5.8)], color, width=1.6, smooth=True)
    _line(canvas, cx, cy, size, [(0.5, -10), (1.9, -8), (0.5, -5.8)], color, width=1.6, smooth=True)


def draw_phone(canvas, cx, cy, size, color):
    """Смартфон."""
    _box(canvas, cx, cy, size, -5.5, -9.5, 5.5, 9.5, 2.8, color)
    _line(canvas, cx, cy, size, [(-1.6, -6.6), (1.6, -6.6)], color)
    _dot(canvas, cx, cy, size, 0, 6.4, 1.3, color)


def draw_book(canvas, cx, cy, size, color):
    """Раскрытая книга."""
    _shape(canvas, cx, cy, size, [(0, -5.5), (-3.2, -7.6), (-9.5, -7.6), (-9.5, 6.4), (-3.2, 6.4), (0, 8.5)], color)
    _shape(canvas, cx, cy, size, [(0, -5.5), (3.2, -7.6), (9.5, -7.6), (9.5, 6.4), (3.2, 6.4), (0, 8.5)], color)


def draw_star(canvas, cx, cy, size, color):
    """Звезда (развлечения)."""
    points = []
    for i in range(10):
        radius = 9.6 if i % 2 == 0 else 4.3
        angle = math.radians(-90 + i * 36)
        points.append((radius * math.cos(angle), radius * math.sin(angle) + 0.6))
    _shape(canvas, cx, cy, size, points, color, fill=color, width=1.6)


def draw_shirt(canvas, cx, cy, size, color):
    """Футболка."""
    _shape(canvas, cx, cy, size, [(-3, -8), (0, -5.6), (3, -8), (9.5, -4.8), (7.4, -0.6), (5, -1.8),
                                  (5, 8.5), (-5, 8.5), (-5, -1.8), (-7.4, -0.6), (-9.5, -4.8)], color)


def draw_health(canvas, cx, cy, size, color):
    """Медицинский крест."""
    _line(canvas, cx, cy, size, [(0, -6.5), (0, 6.5)], color, width=4.8)
    _line(canvas, cx, cy, size, [(-6.5, 0), (6.5, 0)], color, width=4.8)


def draw_dots(canvas, cx, cy, size, color):
    """Три точки — «Другое»."""
    for x in (-6.5, 0, 6.5):
        _dot(canvas, cx, cy, size, x, 0, 2.1, color)


# ---------- иконки категорий доходов ----------
def draw_cap(canvas, cx, cy, size, color):
    """Студенческая шапочка (стипендия)."""
    _shape(canvas, cx, cy, size, [(0, -8), (10, -3.5), (0, 1), (-10, -3.5)], color, fill=color, width=1.4)
    _line(canvas, cx, cy, size, [(-6, -0.5), (-6, 4.5), (0, 7.5), (6, 4.5), (6, -0.5)], color, smooth=True)
    _line(canvas, cx, cy, size, [(8.6, -3), (8.6, 4)], color, width=1.5)
    _dot(canvas, cx, cy, size, 8.6, 5.2, 1.5, color)


def draw_wallet(canvas, cx, cy, size, color):
    """Кошелёк (зарплата)."""
    _line(canvas, cx, cy, size, [(-6.5, -5), (4, -9), (5.6, -5)], color)
    _box(canvas, cx, cy, size, -9, -5, 9, 8, 2.8, color)
    _box(canvas, cx, cy, size, 3, -0.6, 9, 4.6, 2, color)
    _dot(canvas, cx, cy, size, 5.7, 2, 1.1, color)


def draw_briefcase(canvas, cx, cy, size, color):
    """Портфель (подработка)."""
    _line(canvas, cx, cy, size, [(-3.5, -4.5), (-3.5, -8), (3.5, -8), (3.5, -4.5)], color)
    _box(canvas, cx, cy, size, -9.5, -4.5, 9.5, 8.5, 2.6, color)
    _line(canvas, cx, cy, size, [(-9.5, 1.2), (9.5, 1.2)], color)
    _line(canvas, cx, cy, size, [(0, 0), (0, 2.6)], color, width=3.2)


def draw_gift(canvas, cx, cy, size, color):
    """Подарочная коробка с бантом."""
    _box(canvas, cx, cy, size, -8, -1, 8, 9, 1.6, color)
    _box(canvas, cx, cy, size, -9.5, -5, 9.5, -1, 1.6, color)
    _line(canvas, cx, cy, size, [(0, -5), (0, 9)], color)
    _line(canvas, cx, cy, size, [(0, -5), (-3, -9.5), (-7, -8.2), (-5, -5.4), (0, -5)], color, smooth=True)
    _line(canvas, cx, cy, size, [(0, -5), (3, -9.5), (7, -8.2), (5, -5.4), (0, -5)], color, smooth=True)


# ---------- значки интерфейса ----------
def draw_arrow_up(canvas, cx, cy, size, color):
    _line(canvas, cx, cy, size, [(0, 7), (0, -7)], color, width=2.4)
    _line(canvas, cx, cy, size, [(-5.5, -1.5), (0, -7), (5.5, -1.5)], color, width=2.4)


def draw_arrow_down(canvas, cx, cy, size, color):
    _line(canvas, cx, cy, size, [(0, -7), (0, 7)], color, width=2.4)
    _line(canvas, cx, cy, size, [(-5.5, 1.5), (0, 7), (5.5, 1.5)], color, width=2.4)


def draw_chevron_left(canvas, cx, cy, size, color):
    _line(canvas, cx, cy, size, [(3, -7), (-3.5, 0), (3, 7)], color, width=2.4)


def draw_chevron_right(canvas, cx, cy, size, color):
    _line(canvas, cx, cy, size, [(-3, -7), (3.5, 0), (-3, 7)], color, width=2.4)


def draw_calendar(canvas, cx, cy, size, color):
    _box(canvas, cx, cy, size, -8.5, -6.5, 8.5, 8.5, 2.6, color)
    _line(canvas, cx, cy, size, [(-8.5, -1.5), (8.5, -1.5)], color)
    _line(canvas, cx, cy, size, [(-4, -9.5), (-4, -4.5)], color)
    _line(canvas, cx, cy, size, [(4, -9.5), (4, -4.5)], color)
    for x in (-4, 0, 4):
        _dot(canvas, cx, cy, size, x, 3.6, 1.2, color)


def draw_trash(canvas, cx, cy, size, color):
    _line(canvas, cx, cy, size, [(-8.5, -5.5), (8.5, -5.5)], color)
    _line(canvas, cx, cy, size, [(-3, -5.5), (-2.2, -8.5), (2.2, -8.5), (3, -5.5)], color)
    _line(canvas, cx, cy, size, [(-6.5, -5.5), (-5.5, 8.5), (5.5, 8.5), (6.5, -5.5)], color)
    _line(canvas, cx, cy, size, [(-2, -1.5), (-2, 4.8)], color)
    _line(canvas, cx, cy, size, [(2, -1.5), (2, 4.8)], color)


def draw_pie(canvas, cx, cy, size, color):
    """Значок отчёта: круг с вынутым сектором."""
    unit = size / 20
    width = _width(size, 1.8)
    canvas.create_arc(cx - 8.5 * unit, cy - 7.5 * unit, cx + 7.5 * unit, cy + 8.5 * unit,
                      start=90, extent=270, style="arc", outline=color, width=width)
    _line(canvas, cx, cy, size, [(7.5, 0.5), (-0.5, 0.5), (-0.5, -7.5)], color)
    canvas.create_arc(cx - 6.5 * unit, cy - 9.5 * unit, cx + 9.5 * unit, cy + 6.5 * unit,
                      start=0, extent=90, style="pieslice", outline=color, fill=color, width=1)


def draw_download(canvas, cx, cy, size, color):
    _line(canvas, cx, cy, size, [(0, -9), (0, 3.5)], color)
    _line(canvas, cx, cy, size, [(-5, -1.5), (0, 3.5), (5, -1.5)], color)
    _line(canvas, cx, cy, size, [(-9, 3), (-9, 8.5), (9, 8.5), (9, 3)], color)


def draw_plus(canvas, cx, cy, size, color):
    _line(canvas, cx, cy, size, [(0, -7), (0, 7)], color, width=2.4)
    _line(canvas, cx, cy, size, [(-7, 0), (7, 0)], color, width=2.4)


def draw_check(canvas, cx, cy, size, color):
    _line(canvas, cx, cy, size, [(-7, 0.5), (-2.5, 5), (7, -5)], color, width=2.6)


def draw_cross(canvas, cx, cy, size, color):
    _line(canvas, cx, cy, size, [(-6, -6), (6, 6)], color, width=2.6)
    _line(canvas, cx, cy, size, [(-6, 6), (6, -6)], color, width=2.6)


def draw_exclamation(canvas, cx, cy, size, color):
    _line(canvas, cx, cy, size, [(0, -7.5), (0, 2.5)], color, width=3)
    _dot(canvas, cx, cy, size, 0, 7, 1.8, color)


def draw_info(canvas, cx, cy, size, color):
    _dot(canvas, cx, cy, size, 0, -7, 1.8, color)
    _line(canvas, cx, cy, size, [(0, -2.5), (0, 7.5)], color, width=3)


def _speaker(canvas, cx, cy, size, color):
    _shape(canvas, cx, cy, size, [(-9, -3.5), (-5, -3.5), (0, -8), (0, 8), (-5, 3.5), (-9, 3.5)],
           color, fill=color, width=1.4)


def draw_sound_on(canvas, cx, cy, size, color):
    """Динамик со звуковыми волнами (звук включён)."""
    _speaker(canvas, cx, cy, size, color)
    unit = size / 20
    for radius in (4.5, 8.5):
        canvas.create_arc(cx + (1 - radius) * unit, cy - radius * unit,
                          cx + (1 + radius) * unit, cy + radius * unit,
                          start=-45, extent=90, style="arc", outline=color,
                          width=_width(size, 1.8))


def draw_sound_off(canvas, cx, cy, size, color):
    """Динамик с крестиком (звук выключен)."""
    _speaker(canvas, cx, cy, size, color)
    _line(canvas, cx, cy, size, [(3.5, -3.5), (9.5, 3.5)], color)
    _line(canvas, cx, cy, size, [(3.5, 3.5), (9.5, -3.5)], color)


def draw_logo(canvas, cx, cy, size, color, bg):
    """Логотип: скруглённый квадрат цвета bg и три растущих столбика."""
    unit = size / 20
    round_rect(canvas, cx - 10 * unit, cy - 10 * unit, cx + 10 * unit, cy + 10 * unit, 5 * unit, fill=bg)
    _line(canvas, cx, cy, size, [(-5, 5), (-5, 1.5)], color, width=3.2)
    _line(canvas, cx, cy, size, [(0, 5), (0, -1.5)], color, width=3.2)
    _line(canvas, cx, cy, size, [(5, 5), (5, -5)], color, width=3.2)


# ---------- категории: иконка и цвет ----------
CATEGORY_STYLES = {
    # расходы
    "Продукты": (draw_cart, "#E07B24"),
    "Транспорт": (draw_bus, "#2F7FD0"),
    "Кафе": (draw_cup, "#8D5A3B"),
    "Связь": (draw_phone, "#5160C9"),
    "Учебники": (draw_book, "#14919B"),
    "Развлечения": (draw_star, "#C2418B"),
    "Одежда": (draw_shirt, "#8A55C9"),
    "Здоровье": (draw_health, "#DD4B5F"),
    # доходы
    "Стипендия": (draw_cap, "#1F8A70"),
    "Зарплата": (draw_wallet, "#3B9A3F"),
    "Подработка": (draw_briefcase, "#C98E14"),
    "Подарок": (draw_gift, "#E0608A"),
    # общая для обоих типов
    "Другое": (draw_dots, "#7A8884"),
}


def category_color(name):
    """Цвет категории (для неизвестной — серый, как у «Другое»)."""
    return CATEGORY_STYLES.get(name, CATEGORY_STYLES["Другое"])[1]


def draw_category(canvas, name, cx, cy, radius, icon_color="#FFFFFF", circle_color=None):
    """Значок категории: цветной круг и иконка в нём."""
    draw_icon, color = CATEGORY_STYLES.get(name, CATEGORY_STYLES["Другое"])
    canvas.create_oval(cx - radius, cy - radius, cx + radius, cy + radius,
                       fill=circle_color or color, outline="")
    draw_icon(canvas, cx, cy, radius * 1.1, icon_color)
