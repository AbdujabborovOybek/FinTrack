"""Кольцевая диаграмма расходов с легендой. Только рисует то, что ей передали."""

from icons import category_color, draw_category, draw_pie, round_rect
from models import format_money
from widgets import COLORS, FONTS, CanvasWidget, fit_font, fit_text, mix, text_width


class PieChart(CanvasWidget):
    """Кольцо (donut) с итогом в центре и легенда справа: значок категории,
    название, сумма, процент и тонкая полоска доли."""

    THICKNESS = 34       # толщина кольца
    GAP = 1.6            # зазор между секторами, градусы
    ROW_H = 38           # высота строки легенды
    MIN_ROW_H = 32       # меньше строка не сжимается
    ANIMATION_MS = 360   # длительность «прорисовки» кольца

    def __init__(self, parent, width=640, height=340, bg=None):
        super().__init__(parent, width, height, bg)
        self.items = []           # пары (категория, сумма), по убыванию суммы
        self.total = 0
        self._progress = 1.0      # доля прорисовки кольца (для анимации)
        self._job = None

    def draw(self, data, animate=True):
        """data: словарь {категория: сумма}. Старый рисунок стирается."""
        self.items = sorted(data.items(), key=lambda pair: pair[1], reverse=True)
        self.total = sum(data.values())
        if self._job is not None:
            self.after_cancel(self._job)
            self._job = None
        if animate and self.total > 0:
            self._animate(0)
        else:
            self._progress = 1.0
            self.redraw()

    def _animate(self, step):
        """Единственная анимация программы: кольцо плавно прорисовывается."""
        steps = 12
        t = step / steps
        self._progress = 1 - (1 - t) ** 3          # быстро в начале, мягко в конце
        self.redraw()
        if step < steps:
            self._job = self.after(self.ANIMATION_MS // steps, self._animate, step + 1)
        else:
            self._job = None

    def redraw(self):
        self.delete("all")
        width, height = self.box_size()
        if self.total <= 0:
            self._draw_empty(width, height)
            return
        radius = min(height / 2 - 12, 126)
        cx, cy = 12 + radius, height / 2
        self._draw_donut(cx, cy, radius)
        self._draw_legend(cx + radius + 40, width - 8, height)

    def _draw_donut(self, cx, cy, radius):
        r = radius - self.THICKNESS / 2      # дуга рисуется по середине кольца
        box = (cx - r, cy - r, cx + r, cy + r)
        self.create_oval(box, outline=COLORS["field"], width=self.THICKNESS)
        if len(self.items) == 1:
            # дуга на полные 360° не рисуется, поэтому одну категорию рисуем кругом
            extent = 359.9 * self._progress
            self.create_arc(box, start=90, extent=-extent, style="arc",
                            outline=category_color(self.items[0][0]), width=self.THICKNESS)
        else:
            start = 90       # сверху и по часовой стрелке
            for name, value in self.items:
                extent = value / self.total * 360 * self._progress
                if extent - self.GAP > 0.5:
                    self.create_arc(box, start=start - self.GAP / 2, extent=-(extent - self.GAP),
                                    style="arc", outline=category_color(name), width=self.THICKNESS)
                start -= extent
        total = format_money(self.total)
        inner = 2 * (radius - self.THICKNESS) - 24     # ширина «дырки» кольца
        self.create_text(cx, cy - 10, text=total, fill=COLORS["ink"],
                         font=fit_font(FONTS["money_l"], total, inner))
        self.create_text(cx, cy + 16, text="всего расходов", fill=COLORS["muted"],
                         font=FONTS["label"])

    def _legend_rows(self, height):
        """Строки легенды, которые влезают по высоте. Если категорий слишком
        много, хвост списка сворачивается в одну строку «Ещё N»."""
        max_rows = max(1, int((height - 12) // self.MIN_ROW_H))
        if len(self.items) <= max_rows:
            return list(self.items)
        shown = self.items[:max_rows - 1]
        rest = self.items[max_rows - 1:]
        return shown + [(f"Ещё {len(rest)}", sum(value for name, value in rest))]

    def _draw_legend(self, x1, x2, height):
        rows = self._legend_rows(height)
        row_h = min(self.ROW_H, (height - 12) / len(rows))
        y = (height - len(rows) * row_h) / 2
        for name, value in rows:
            color = category_color(name)
            share = value / self.total
            cy = y + row_h / 2
            draw_category(self, name, x1 + 14, cy, 14)
            percent = f"{share * 100:.0f}%" if share >= 0.005 else "<1%"
            self.create_text(x2, cy - 7, anchor="e", text=percent,
                             fill=COLORS["muted"], font=FONTS["small_bold"])
            money = format_money(value)
            money_font = fit_font(FONTS["money"], money, (x2 - x1) / 2)
            money_w = text_width(money_font, money)
            self.create_text(x2 - 48, cy - 7, anchor="e", text=money, fill=COLORS["ink"],
                             font=money_font)
            name_x = x1 + 38
            self.create_text(name_x, cy - 7, anchor="w", fill=COLORS["ink"], font=FONTS["text"],
                             text=fit_text(FONTS["text"], name, x2 - 48 - money_w - 16 - name_x))
            round_rect(self, name_x, cy + 8, x2, cy + 12, 2, fill=COLORS["field"])
            filled = name_x + max(4, (x2 - name_x) * share * self._progress)
            round_rect(self, name_x, cy + 8, filled, cy + 12, 2, fill=color)
            y += row_h

    def _draw_empty(self, width, height):
        cx, cy = width / 2, height / 2 - 24
        self.create_oval(cx - 40, cy - 40, cx + 40, cy + 40,
                         fill=mix(COLORS["amber"], COLORS["surface"], 0.75), outline="")
        draw_pie(self, cx, cy, 38, COLORS["header"])
        self.create_text(cx, cy + 64, text="Нет расходов за этот период", fill=COLORS["ink"],
                         font=FONTS["title"])
        self.create_text(cx, cy + 90, text="Выберите другой месяц стрелками вверху",
                         fill=COLORS["muted"], font=FONTS["text"])
