"""Список истории операций, нарисованный на холсте."""

from datetime import date

from icons import draw_category, draw_plus, draw_trash, draw_wallet, round_rect
from models import format_money
from widgets import COLORS, FONTS, CanvasWidget, fit_font, fit_text, mix, short_date, text_width


class HistoryTable(CanvasWidget):
    """Строки операций: значок категории, категория и комментарий, дата и сумма.
    Только показывает переданные операции; удаление поручает функции on_delete."""

    ROW_H = 58

    def __init__(self, parent, on_delete=None):
        super().__init__(parent, width=400, height=300)
        self.on_delete = on_delete
        self._items = []
        self._selected = None     # номер выделенной строки
        self._hover = None        # номер строки под курсором
        self._trash_hover = False
        self._top = 0             # номер первой видимой строки (прокрутка — целыми строками)
        self._touchpad = 0        # накопленный сдвиг тачпада, пиксели
        self.empty_title = ""
        self.empty_text = ""
        self.configure(takefocus=1)
        self.bind("<Motion>", self._on_motion)
        self.bind("<Leave>", self._on_leave)
        self.bind("<Button-1>", self._on_click)
        self.bind("<MouseWheel>", self._on_wheel)
        self.bind("<Button-4>", lambda event: self._scroll(-1))   # колесо в Linux
        self.bind("<Button-5>", lambda event: self._scroll(1))
        try:
            self.bind("<TouchpadScroll>", self._on_touchpad)   # есть только в Tk 9
        except Exception:
            pass
        self.bind("<Up>", lambda event: self._move_selection(-1))
        self.bind("<Down>", lambda event: self._move_selection(1))
        self.bind("<Delete>", lambda event: self._delete())
        self.bind("<BackSpace>", lambda event: self._delete())

    # ---------- данные ----------
    def show(self, transactions, empty_title="", empty_text=""):
        """Показывает операции (в том же порядке). Если список пуст —
        рисует приглашение empty_title / empty_text."""
        self._items = list(transactions)
        self._selected = None
        self._hover = None
        self.empty_title = empty_title
        self.empty_text = empty_text
        self._top = 0
        self.redraw()

    def items(self):
        """Операции, которые сейчас показаны."""
        return list(self._items)

    def selected(self):
        """Выделенные операции (список из одной или пустой)."""
        if self._selected is None:
            return []
        return [self._items[self._selected]]

    def select_index(self, index):
        """Выделяет строку и прокручивает к ней."""
        if 0 <= index < len(self._items):
            self._selected = index
            self._scroll_to(index)
            self.redraw()

    # ---------- мышь и клавиатура ----------
    def _row_at(self, y):
        """Номер операции в строке под точкой y (или None)."""
        if y < 0 or y >= self._visible_rows() * self.ROW_H:
            return None
        index = self._top + int(y // self.ROW_H)
        return index if index < len(self._items) else None

    def _over_trash(self, x):
        return x >= self.box_size()[0] - 50

    def _on_motion(self, event):
        row = self._row_at(event.y)
        trash = row is not None and self._over_trash(event.x)
        if row != self._hover or trash != self._trash_hover:
            self._hover, self._trash_hover = row, trash
            self.configure(cursor="hand2" if row is not None else "arrow")
            self.redraw()

    def _on_leave(self, event):
        self._hover, self._trash_hover = None, False
        self.redraw()

    def _on_click(self, event):
        self.focus_set()
        row = self._row_at(event.y)
        self._selected = row
        self.redraw()
        if row is not None and self._over_trash(event.x):
            self._delete()

    def _delete(self):
        if self._selected is not None and self.on_delete:
            self.on_delete()

    def _move_selection(self, delta):
        if self._items:
            current = -1 if self._selected is None else self._selected
            self.select_index(max(0, min(len(self._items) - 1, current + delta)))

    # ---------- прокрутка ----------
    # Прокручиваем целыми строками: внизу никогда не бывает обрезанной строки.
    def _visible_rows(self):
        return max(1, int(self.box_size()[1] // self.ROW_H))

    def _scroll(self, rows):
        """Сдвиг списка на rows строк (минус — вверх)."""
        last_top = max(0, len(self._items) - self._visible_rows())
        top = max(0, min(last_top, self._top + rows))
        if top != self._top:
            self._top = top
            self.redraw()

    def _on_wheel(self, event):
        # на разных системах delta разного размера, поэтому берём только знак
        self._scroll(-1 if event.delta > 0 else 1)

    def _on_touchpad(self, event):
        # Tk 9: в младших 16 битах delta лежит сдвиг по вертикали (со знаком)
        dy = event.delta & 0xFFFF
        if dy >= 0x8000:
            dy -= 0x10000
        self._touchpad -= dy
        if abs(self._touchpad) >= self.ROW_H / 2:     # набралось полстроки — сдвигаем
            self._scroll(1 if self._touchpad > 0 else -1)
            self._touchpad = 0

    def _scroll_to(self, index):
        """Прокручивает так, чтобы строка index была видна."""
        visible = self._visible_rows()
        if index < self._top:
            self._top = index
        elif index >= self._top + visible:
            self._top = index - visible + 1

    def _draw_scrollbar(self):
        """Тонкий индикатор прокрутки справа (только если строки не влезают)."""
        width, height = self.box_size()
        visible, total = self._visible_rows(), len(self._items)
        if total <= visible:
            return
        bar_h = max(36, height * visible / total)
        bar_y = self._top / (total - visible) * (height - bar_h)
        round_rect(self, width - 5, bar_y + 2, width - 1, bar_y + bar_h - 2, 2, fill="#C3CEC9")

    # ---------- рисование ----------
    def redraw(self):
        self.delete("all")
        width, height = self.box_size()
        if not self._items:
            self._draw_empty(width, height)
            return
        # рисуем только видимые строки, поэтому длинная история не тормозит
        self._top = max(0, min(self._top, len(self._items) - self._visible_rows()))
        last = min(len(self._items), self._top + self._visible_rows())
        today = date.today()
        for index in range(self._top, last):
            self._draw_row(index, self._items[index], width, today)
        self._draw_scrollbar()

    def _draw_row(self, index, t, width, today):
        y1 = (index - self._top) * self.ROW_H
        y2 = y1 + self.ROW_H
        cy = (y1 + y2) / 2
        right = width - 10          # место под индикатор прокрутки
        if index == self._selected:
            round_rect(self, 0, y1 + 3, right, y2 - 3, 10, fill=COLORS["selected"])
            round_rect(self, 0, y1 + 16, 4, y2 - 16, 2, fill=COLORS["amber"])
        elif index == self._hover:
            round_rect(self, 0, y1 + 3, right, y2 - 3, 10, fill=COLORS["hover"])
        elif index < min(len(self._items), self._top + self._visible_rows()) - 1 \
                and index + 1 != self._selected and index + 1 != self._hover:
            self.create_line(62, y2, right - 8, y2, fill="#E8EDEB")

        draw_category(self, t.category, 32, cy, 18)
        # справа налево: сумма, дата, затем текст на всё оставшееся место
        sign = "+" if t.signed_amount() > 0 else "\u2212"   # настоящий знак минуса
        money = sign + format_money(t.amount)
        money_font = fit_font(FONTS["money"], money, 190)
        money_right = right - 48
        color = COLORS["income"] if t.kind == "income" else COLORS["expense"]
        self.create_text(money_right, cy, anchor="e", text=money, fill=color, font=money_font)
        date_right = money_right - max(text_width(money_font, money), 110) - 26
        date_text = short_date(t.date, today)
        self.create_text(date_right, cy, anchor="e", text=date_text,
                         fill=COLORS["muted"], font=FONTS["label"])

        text_x = 62
        text_w = date_right - text_width(FONTS["label"], date_text) - 24 - text_x
        self.create_text(text_x, cy - 9, anchor="w", text=fit_text(FONTS["text_bold"], t.category, text_w),
                         fill=COLORS["ink"], font=FONTS["text_bold"])
        subtitle = t.comment or t.kind_name()
        self.create_text(text_x, cy + 10, anchor="w", text=fit_text(FONTS["label"], subtitle, text_w),
                         fill=COLORS["muted"], font=FONTS["label"])

        # корзина видна у строки под курсором и у выделенной
        if index in (self._hover, self._selected):
            trash_x = right - 22
            hot = index == self._hover and self._trash_hover
            if hot:
                self.create_oval(trash_x - 15, cy - 15, trash_x + 15, cy + 15,
                                 fill=mix(COLORS["expense"], COLORS["surface"], 0.84), outline="")
            draw_trash(self, trash_x, cy, 17, COLORS["expense"] if hot else COLORS["muted"])

    def _draw_empty(self, width, height):
        """Пустой список: рисунок и приглашение добавить первую запись."""
        cx, cy = width / 2, height / 2 - 40
        self.create_oval(cx - 48, cy - 48, cx + 48, cy + 48, fill=COLORS["selected"], outline="")
        draw_wallet(self, cx, cy, 46, COLORS["header"])
        self.create_oval(cx + 22, cy + 22, cx + 50, cy + 50, fill=COLORS["amber"],
                         outline=COLORS["surface"], width=3)
        draw_plus(self, cx + 36, cy + 36, 14, COLORS["surface"])
        self.create_text(cx, cy + 78, text=self.empty_title, fill=COLORS["ink"],
                         font=FONTS["title"])
        self.create_text(cx, cy + 104, text=self.empty_text, fill=COLORS["muted"],
                         font=FONTS["text"], justify="center", anchor="n", width=320)
