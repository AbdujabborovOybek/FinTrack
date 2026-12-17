"""Форма добавления операции и выбор категории плитками с иконками."""

import tkinter as tk
from datetime import date

from icons import category_color, draw_calendar, draw_category, draw_plus, round_rect
from models import TYPES, format_date
from widgets import (COLORS, FONTS, Card, CanvasButton, CanvasWidget, SegmentedControl,
                     TextField, fit_text, mix)


class CategoryPicker(CanvasWidget):
    """Сетка плиток-категорий: цветной значок и подпись. Выбранная плитка залита
    цветом категории. Выбор хранится в StringVar (его можно менять из кода)."""

    COLUMNS = 3
    ROWS = 3          # высота постоянная, чтобы форма не прыгала при смене типа
    CHIP_H = 56
    GAP = 8

    def __init__(self, parent, variable, width):
        height = self.ROWS * self.CHIP_H + (self.ROWS - 1) * self.GAP
        super().__init__(parent, width, height)
        self.variable = variable
        self.categories = []
        self.hover = None
        self.configure(cursor="hand2")
        variable.trace_add("write", lambda *args: self.redraw())
        self.bind("<Motion>", self._on_motion)
        self.bind("<Leave>", self._on_leave)
        self.bind("<Button-1>", self._on_click)

    def set_categories(self, names):
        self.categories = list(names)
        self.hover = None
        self.redraw()

    def _chip_box(self, index):
        """Координаты плитки номер index."""
        width = self.box_size()[0]
        chip_w = (width - (self.COLUMNS - 1) * self.GAP) / self.COLUMNS
        row, column = divmod(index, self.COLUMNS)
        x1 = column * (chip_w + self.GAP)
        y1 = row * (self.CHIP_H + self.GAP)
        return x1, y1, x1 + chip_w, y1 + self.CHIP_H

    def _index_at(self, x, y):
        for index in range(len(self.categories)):
            x1, y1, x2, y2 = self._chip_box(index)
            if x1 <= x <= x2 and y1 <= y <= y2:
                return index
        return None

    def _on_motion(self, event):
        index = self._index_at(event.x, event.y)
        if index != self.hover:
            self.hover = index
            self.configure(cursor="hand2" if index is not None else "arrow")
            self.redraw()

    def _on_leave(self, event):
        self.hover = None
        self.redraw()

    def _on_click(self, event):
        index = self._index_at(event.x, event.y)
        if index is not None:
            self.variable.set(self.categories[index])

    def redraw(self):
        self.delete("all")
        for index, name in enumerate(self.categories):
            x1, y1, x2, y2 = self._chip_box(index)
            color = category_color(name)
            cx = (x1 + x2) / 2
            if name == self.variable.get():
                round_rect(self, x1, y1, x2, y2, 10, fill=color)
                draw_category(self, name, cx, y1 + 21, 13, icon_color=color,
                              circle_color=COLORS["surface"])
                self.create_text(cx, y2 - 11, fill=COLORS["surface"], font=FONTS["small_bold"],
                                 text=fit_text(FONTS["small_bold"], name, x2 - x1 - 10))
            else:
                fill = mix(color, COLORS["surface"], 0.88) if index == self.hover else COLORS["field"]
                round_rect(self, x1, y1, x2, y2, 10, fill=fill)
                draw_category(self, name, cx, y1 + 21, 13, icon_color=color,
                              circle_color=mix(color, COLORS["surface"], 0.84))
                self.create_text(cx, y2 - 11, fill=COLORS["ink"], font=FONTS["small"],
                                 text=fit_text(FONTS["small"], name, x2 - x1 - 10))


class TransactionForm(Card):
    """Карточка с полями ввода. Сама ничего не сохраняет: при нажатии
    «Добавить» вызывает функцию on_submit, которую передало главное окно."""

    WIDTH = 330

    def __init__(self, parent, on_submit):
        super().__init__(parent, width=self.WIDTH, height=500)
        self._on_submit = on_submit
        self.kind_var = tk.StringVar(value="expense")
        self.category_var = tk.StringVar()
        self.date_var = tk.StringVar(value=format_date(date.today()))
        self._build()
        # смена типа (щелчком или из кода) обновляет список категорий
        self.kind_var.trace_add("write", lambda *args: self._update_categories())
        self._update_categories()

    def _build(self):
        body = self.body
        inner = self.WIDTH - 2 * self.padding
        tk.Label(body, text="Новая операция", font=FONTS["title"], bg=COLORS["surface"],
                 fg=COLORS["ink"]).pack(anchor="w", pady=(0, 12))

        # подписи типов берём из самих классов операций
        options = [(code, TYPES[code].kind_name()) for code in ("income", "expense")]
        self.kind_switch = SegmentedControl(body, options, self.kind_var, inner,
                                            accents={"income": COLORS["income"],
                                                     "expense": COLORS["expense"]})
        self.kind_switch.pack(pady=(0, 14))

        self.amount_field = TextField(body, inner, 52, placeholder="Сумма", suffix="₽",
                                      font=FONTS["money_field"])
        self.amount_field.pack(pady=(0, 14))

        tk.Label(body, text="Категория", font=FONTS["label"], bg=COLORS["surface"],
                 fg=COLORS["muted"]).pack(anchor="w", pady=(0, 6))
        self.category_picker = CategoryPicker(body, self.category_var, inner)
        self.category_picker.pack(pady=(0, 14))

        row = tk.Frame(body, bg=COLORS["surface"])
        row.pack(fill="x", pady=(0, 16))
        self.date_field = TextField(row, 138, icon=draw_calendar, textvariable=self.date_var,
                                    on_icon=self._set_today)
        self.date_field.pack(side="left")
        self.comment_field = TextField(row, inner - 138 - 8, placeholder="Комментарий")
        self.comment_field.pack(side="right")

        self.add_button = CanvasButton(body, "Добавить", self.submit, icon=draw_plus,
                                       width=inner, height=44)
        self.add_button.pack()

        # голые Entry внутри полей (их используют и скрипты проверки)
        self.amount_entry = self.amount_field.entry
        self.date_entry = self.date_field.entry
        self.comment_entry = self.comment_field.entry
        for entry in (self.amount_entry, self.date_entry, self.comment_entry):
            entry.bind("<Return>", lambda event: self.submit())
            entry.bind("<KP_Enter>", lambda event: self.submit())

    def _set_today(self):
        """Щелчок по значку календаря подставляет сегодняшнюю дату."""
        self.date_var.set(format_date(date.today()))

    def _update_categories(self):
        """Список категорий зависит от выбранного типа операции."""
        categories = TYPES[self.kind_var.get()].categories()
        self.category_picker.set_categories(categories)
        if self.category_var.get() not in categories:
            self.category_var.set(categories[0])

    def categories(self):
        """Категории, которые сейчас показаны в форме."""
        return list(self.category_picker.categories)

    def set_kind(self, kind):
        self.kind_var.set(kind)

    def submit(self):
        """Передаёт введённые данные главному окну; если приняты — очищает поля."""
        accepted = self._on_submit(self.kind_var.get(), self.amount_entry.get(),
                                   self.category_var.get(), self.date_entry.get(),
                                   self.comment_entry.get())
        if accepted:
            self.amount_entry.delete(0, "end")
            self.comment_entry.delete(0, "end")
            self.amount_entry.focus_set()
        return accepted
