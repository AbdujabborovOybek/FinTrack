"""Оформление FinTrack и собственные элементы управления.

Стандартных кнопок и списков здесь нет: каждый элемент — наследник
CanvasWidget (то есть tk.Canvas) и сам рисует себя в методе redraw().
"""

import tkinter as tk
import tkinter.font as tkfont

from models import format_money

from icons import (draw_check, draw_chevron_left, draw_chevron_right, draw_cross,
                   draw_exclamation, draw_info, draw_trash, round_rect)

COLORS = {
    "bg": "#EEF2F0",         # фон окна (бледный серо-зелёный)
    "ink": "#1D2D2A",        # основной текст
    "header": "#1D3B36",     # тёмно-зелёная шапка
    "income": "#1F8A70",
    "expense": "#D1495B",
    "amber": "#EDAE49",      # выделение
    "surface": "#FFFFFF",    # карточки
    "muted": "#6B7B77",      # второстепенный текст
    "line": "#DCE4E1",       # тонкие рамки и разделители
    "field": "#F3F6F5",      # фон полей ввода
    "track": "#E6ECE9",      # подложка переключателей
    "hover": "#F2F6F4",      # строка под курсором
    "selected": "#FCEFD6",   # выделенная строка (светлый янтарь)
    "scrim": "#5F7470",      # затемнение под диалогом
}

# Шрифты заполняются в init_fonts(), когда уже создано окно Tk
FONTS = {}

ALL = "Все"   # значение фильтра «все месяцы» / «все типы»
MONTHS = ["Январь", "Февраль", "Март", "Апрель", "Май", "Июнь", "Июль",
          "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь"]
MONTHS_SHORT = ["янв", "фев", "мар", "апр", "мая", "июн", "июл",
                "авг", "сен", "окт", "ноя", "дек"]


# ---------- шрифты, цвета, текст ----------
def pick_font(root, families):
    """Первое семейство из списка, которое установлено в системе."""
    installed = set(tkfont.families(root))
    for family in families:
        if family in installed:
            return family
    return families[-1]


def init_fonts(root):
    """Выбирает шрифты для macOS и Windows. Размеры в пикселях (отрицательные),
    чтобы на обеих системах разметка совпадала."""
    ui = pick_font(root, ["Avenir Next", "Segoe UI", "Helvetica"])
    money = pick_font(root, ["Charter", "Georgia", "Times New Roman"])
    FONTS.update({
        "small": (ui, -11),
        "small_bold": (ui, -11, "bold"),
        "label": (ui, -12),
        "text": (ui, -13),
        "text_bold": (ui, -13, "bold"),
        "title": (ui, -17, "bold"),
        "heading": (ui, -22, "bold"),
        "money_xl": (money, -34),
        "money_l": (money, -20),
        "money": (money, -16),
        "money_field": (money, -22),
    })


_measure_fonts = {}   # шрифт -> объект tkfont.Font (создаём один раз)


def text_width(font, text):
    """Ширина строки в пикселях (tkinter.font.Font.measure)."""
    if font not in _measure_fonts:
        _measure_fonts[font] = tkfont.Font(font=font)
    return _measure_fonts[font].measure(text)


def fit_font(font, text, max_width, smallest=10):
    """Уменьшает размер шрифта, пока строка не влезет в max_width пикселей."""
    family, size, rest = font[0], -font[1], tuple(font[2:])
    while size > smallest and text_width((family, -size) + rest, text) > max_width:
        size -= 1
    return (family, -size) + rest


def fit_text(font, text, max_width):
    """Обрезает строку многоточием, чтобы она влезла в max_width."""
    if text_width(font, text) <= max_width:
        return text
    while text and text_width(font, text + "…") > max_width:
        text = text[:-1]
    return text.rstrip() + "…"


def mix(color1, color2, share):
    """Смешивает два цвета '#rrggbb': share=0 даёт color1, share=1 — color2."""
    a = [int(color1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(color2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(round(x + (y - x) * share) for x, y in zip(a, b))


def money_text(value):
    """Сумма для экрана: как format_money, но с настоящим знаком минуса."""
    return format_money(value).replace("-", "\u2212")


def month_title(key):
    """'12.2026' -> 'Декабрь 2026'; 'Все' -> 'Всё время'."""
    if key == ALL:
        return "Всё время"
    month, year = key.split(".")
    return f"{MONTHS[int(month) - 1]} {year}"


def month_caption(key):
    """Подпись периода: 'за декабрь 2026' или 'за всё время'."""
    return "за " + month_title(key).lower()


def short_date(value, today):
    """Дата для строки истории: '14 дек' (год добавляем, если он не текущий)."""
    text = f"{value.day} {MONTHS_SHORT[value.month - 1]}"
    return text if value.year == today.year else f"{text} {value.year}"


# ---------- базовый класс ----------
class CanvasWidget(tk.Canvas):
    """Базовый класс всех нарисованных элементов: холст без рамки,
    фон как у родителя, перерисовка при изменении размера."""

    def __init__(self, parent, width=10, height=10, bg=None):
        if bg is None:
            bg = parent.cget("bg")
        super().__init__(parent, width=width, height=height, bg=bg,
                         highlightthickness=0, bd=0)
        self.bind("<Configure>", lambda event: self.redraw())

    def box_size(self):
        """Текущие ширина и высота (до первого показа — заказанные)."""
        width, height = self.winfo_width(), self.winfo_height()
        if width <= 1:
            width, height = int(self.cget("width")), int(self.cget("height"))
        return width, height

    def redraw(self):
        """Рисует элемент заново. Переопределяется в подклассах."""


# ---------- кнопки ----------
class CanvasButton(CanvasWidget):
    """Кнопка с текстом и необязательной иконкой.
    Состояния: normal, hover, pressed, disabled."""

    # стиль: (фон, фон при наведении, фон при нажатии, цвет текста, рамка)
    STYLES = {
        "primary": (COLORS["header"], "#2B524B", "#132925", "#FFFFFF", None),
        "secondary": (COLORS["surface"], "#F1F5F3", "#E2E9E6", COLORS["ink"], COLORS["line"]),
        "danger": (COLORS["expense"], "#BB3D4F", "#A03344", "#FFFFFF", None),
        "ghost": (None, "#E3EAE7", "#D3DDD9", COLORS["ink"], None),
        "on_dark": (None, "#2B524B", "#132925", "#CFE0DA", None),   # кнопка на тёмной шапке
    }

    def __init__(self, parent, text="", command=None, icon=None, style="primary",
                 width=None, height=40, bg=None):
        self.text = text
        self.icon = icon
        self.command = command
        self.style = style
        self.state = "normal"
        if width is None:
            width = text_width(FONTS["text_bold"], text) + (26 if icon else 0) + 40
        super().__init__(parent, width, height, bg)
        self.configure(cursor="hand2")
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<ButtonRelease-1>", self._on_release)

    # --- состояния ---
    def _set_state(self, state):
        if self.state != "disabled" and state != self.state:
            self.state = state
            self.redraw()

    def _on_enter(self, event):
        self._set_state("hover")

    def _on_leave(self, event):
        self._set_state("normal")

    def _on_press(self, event):
        self._set_state("pressed")

    def _on_release(self, event):
        if self.state != "pressed":
            return
        width, height = self.box_size()
        inside = 0 <= event.x < width and 0 <= event.y < height
        self._set_state("hover" if inside else "normal")
        if inside:
            self.invoke()

    def set_enabled(self, enabled):
        """Включает или выключает кнопку (выключенная бледнеет и не нажимается)."""
        if enabled == (self.state != "disabled"):
            return
        self.state = "normal" if enabled else "disabled"
        self.configure(cursor="hand2" if enabled else "arrow")
        self.redraw()

    def invoke(self):
        """Нажать кнопку (так же делает щелчок мыши)."""
        if self.state != "disabled" and self.command:
            return self.command()
        return None

    # --- рисование ---
    def colors(self):
        """Цвета (фон, текст, рамка) для текущего состояния."""
        normal, hover, pressed, fg, border = self.STYLES[self.style]
        fill = {"hover": hover, "pressed": pressed}.get(self.state, normal)
        if self.state == "disabled":
            base = self.cget("bg")
            fill = mix(normal, base, 0.5) if normal else None
            fg = mix(fg, normal or base, 0.6)
        return fill, fg, border

    def redraw(self):
        self.delete("all")
        width, height = self.box_size()
        fill, fg, border = self.colors()
        if fill:
            round_rect(self, 1, 1, width - 1, height - 1, min(10, height / 2),
                       fill=fill, outline=border or fill)
        content = text_width(FONTS["text_bold"], self.text) + (26 if self.icon else 0)
        x = (width - content) / 2
        if self.icon:
            self.icon(self, x + 9, height / 2, 18, fg)
            x += 26
        self.create_text(x, height / 2, anchor="w", fill=fg, font=FONTS["text_bold"],
                         text=fit_text(FONTS["text_bold"], self.text, width - x - 12))


class IconButton(CanvasButton):
    """Круглая кнопка только с иконкой (стрелки переключателя месяцев)."""

    def __init__(self, parent, icon, command=None, size=30, style="ghost", bg=None):
        super().__init__(parent, "", command, icon, style, width=size, height=size, bg=bg)

    def redraw(self):
        self.delete("all")
        width, height = self.box_size()
        fill, fg, border = self.colors()
        if fill:
            self.create_oval(1, 1, width - 1, height - 1, fill=fill, outline=border or fill)
        self.icon(self, width / 2, height / 2, width * 0.5, fg)


# ---------- переключатели ----------
class SegmentedControl(CanvasWidget):
    """Сегментный переключатель (Доход/Расход, Все/Доходы/Расходы).
    Значение хранится в StringVar, поэтому его можно менять и из кода."""

    def __init__(self, parent, options, variable, width, height=36, accents=None,
                 command=None, bg=None):
        super().__init__(parent, width, height, bg)
        self.options = options            # список пар (значение, подпись)
        self.variable = variable
        self.accents = accents or {}      # значение -> цвет выбранного сегмента
        self.command = command
        self.hover = None
        self.configure(cursor="hand2")
        variable.trace_add("write", lambda *args: self.redraw())
        self.bind("<Motion>", self._on_motion)
        self.bind("<Leave>", self._on_leave)
        self.bind("<Button-1>", self._on_click)

    def _index_at(self, x):
        width = self.box_size()[0]
        return max(0, min(len(self.options) - 1, int(x / (width / len(self.options)))))

    def _on_motion(self, event):
        index = self._index_at(event.x)
        if index != self.hover:
            self.hover = index
            self.redraw()

    def _on_leave(self, event):
        self.hover = None
        self.redraw()

    def _on_click(self, event):
        value = self.options[self._index_at(event.x)][0]
        if value != self.variable.get():
            self.variable.set(value)
            if self.command:
                self.command(value)

    def redraw(self):
        self.delete("all")
        width, height = self.box_size()
        round_rect(self, 0, 0, width, height, height / 2, fill=COLORS["track"])
        segment = width / len(self.options)
        for index, (value, label) in enumerate(self.options):
            x1, x2 = index * segment + 3, (index + 1) * segment - 3
            if value == self.variable.get():
                accent = self.accents.get(value, COLORS["header"])
                round_rect(self, x1, 3, x2, height - 3, (height - 6) / 2, fill=accent)
                color, font = "#FFFFFF", FONTS["text_bold"]
            elif index == self.hover:
                round_rect(self, x1, 3, x2, height - 3, (height - 6) / 2, fill=COLORS["surface"])
                color, font = COLORS["ink"], FONTS["text"]
            else:
                color, font = COLORS["muted"], FONTS["text"]
            self.create_text((x1 + x2) / 2, height / 2, fill=color, font=font,
                             text=fit_text(font, label, x2 - x1 - 12))


class MonthSwitcher(CanvasWidget):
    """Переключатель месяца: стрелка, «Декабрь 2026», стрелка.
    Месяцы идут от старых к новым, последним идёт «Всё время»."""

    def __init__(self, parent, variable, command=None, width=230, height=38,
                 fill=COLORS["field"], bg=None):
        super().__init__(parent, width, height, bg)
        self.variable = variable
        self.command = command
        self.fill = fill
        self.values = [ALL]
        # кнопки чуть меньше высоты, чтобы их углы не вылезали за скругление
        self.prev_button = IconButton(self, draw_chevron_left, lambda: self.step(-1),
                                      size=height - 12, bg=fill)
        self.next_button = IconButton(self, draw_chevron_right, lambda: self.step(1),
                                      size=height - 12, bg=fill)
        variable.trace_add("write", lambda *args: self.redraw())

    def set_values(self, months):
        """months — месяцы 'ММ.ГГГГ' от новых к старым (как отдаёт Wallet.months())."""
        self.values = list(reversed(months)) + [ALL]
        self.redraw()

    def _index(self):
        value = self.variable.get()
        return self.values.index(value) if value in self.values else len(self.values) - 1

    def step(self, delta):
        """Сдвиг на месяц назад (-1) или вперёд (+1)."""
        index = self._index() + delta
        if 0 <= index < len(self.values):
            self.variable.set(self.values[index])
            if self.command:
                self.command()

    def redraw(self):
        self.delete("all")
        width, height = self.box_size()
        round_rect(self, 0, 0, width, height, height / 2, fill=self.fill)
        self.create_window(7, 6, anchor="nw", window=self.prev_button)
        self.create_window(width - 7, 6, anchor="ne", window=self.next_button)
        title = fit_text(FONTS["text_bold"], month_title(self.variable.get()), width - 2 * height)
        self.create_text(width / 2, height / 2, text=title, fill=COLORS["ink"],
                         font=FONTS["text_bold"])
        index = self._index()
        self.prev_button.set_enabled(index > 0)
        self.next_button.set_enabled(index < len(self.values) - 1)


# ---------- поле ввода ----------
class TextField(CanvasWidget):
    """Скруглённое поле ввода. Внутри — голый tk.Entry только как курсор
    и текст; рамка, иконка, подсказка и суффикс нарисованы на холсте."""

    def __init__(self, parent, width, height=42, placeholder="", icon=None, suffix="",
                 font=None, textvariable=None, on_icon=None, bg=None):
        super().__init__(parent, width, height, bg)
        self.placeholder = placeholder
        self.icon = icon
        self.suffix = suffix
        self.on_icon = on_icon            # что делать при щелчке по иконке
        self.focused = False
        self.hover = False
        self.var = textvariable or tk.StringVar()
        self.entry = tk.Entry(self, textvariable=self.var, relief="flat", bd=0,
                              highlightthickness=0, font=font or FONTS["text"],
                              bg=COLORS["field"], fg=COLORS["ink"],
                              insertbackground=COLORS["ink"],
                              selectbackground=COLORS["selected"],
                              selectforeground=COLORS["ink"])
        self.configure(cursor="xterm")
        self.var.trace_add("write", lambda *args: self._sync_placeholder())
        self.entry.bind("<FocusIn>", lambda event: self._set_focus(True))
        self.entry.bind("<FocusOut>", lambda event: self._set_focus(False))
        for widget in (self, self.entry):
            widget.bind("<Enter>", lambda event: self._set_hover(True))
            widget.bind("<Leave>", self._on_leave)
        self.bind("<Button-1>", self._on_click)

    def get(self):
        return self.var.get()

    def _set_focus(self, focused):
        self.focused = focused
        self.redraw()

    def _set_hover(self, hover):
        if hover != self.hover:
            self.hover = hover
            self.redraw()

    def _on_leave(self, event):
        # уход курсора с холста на Entry внутри него — это ещё не «ушёл с поля»
        x, y = self.winfo_pointerxy()
        inside = (self.winfo_rootx() <= x < self.winfo_rootx() + self.winfo_width()
                  and self.winfo_rooty() <= y < self.winfo_rooty() + self.winfo_height())
        self._set_hover(inside)

    def _on_click(self, event):
        if self.icon and self.on_icon and event.x < 40:
            self.on_icon()
        self.focused = True
        self.redraw()             # сначала показываем Entry, потом отдаём ему фокус
        self.entry.focus_set()
        self.entry.icursor("end")

    def redraw(self):
        self.delete("all")
        width, height = self.box_size()
        if self.focused:
            fill, border, border_width = COLORS["surface"], COLORS["amber"], 2
        else:
            fill, border_width = COLORS["field"], 1
            border = "#BCCAC5" if self.hover else COLORS["line"]
        round_rect(self, 1, 1, width - 1, height - 1, 9, fill=fill, outline=border,
                   width=border_width)
        left, right = 14, width - 12
        if self.icon:
            color = COLORS["ink"] if self.focused else COLORS["muted"]
            self.icon(self, 24, height / 2, 18, color)
            left = 42
        if self.suffix:
            self.create_text(width - 16, height / 2, anchor="e", text=self.suffix,
                             fill=COLORS["muted"], font=self.entry.cget("font"))
            right = width - 24 - text_width(self.entry.cget("font"), self.suffix)
        self.entry.configure(bg=fill)
        self.create_window(left, height / 2, anchor="w", window=self.entry,
                           width=right - left, tags="entry")
        self.create_text(left, height / 2, anchor="w",
                         text=fit_text(FONTS["text"], self.placeholder, right - left),
                         fill=COLORS["muted"], font=FONTS["text"], tags="placeholder")
        self._sync_placeholder()

    def _sync_placeholder(self):
        """Пустое поле без фокуса показывает подсказку вместо Entry."""
        empty = not self.var.get() and not self.focused and self.placeholder
        self.itemconfigure("entry", state="hidden" if empty else "normal")
        self.itemconfigure("placeholder", state="normal" if empty else "hidden")


# ---------- карточка ----------
class Card(CanvasWidget):
    """Белая карточка со скруглёнными углами. Содержимое кладут в self.body."""

    def __init__(self, parent, width=300, height=200, padding=18, radius=14):
        super().__init__(parent, width, height)
        self.padding = padding
        self.radius = radius
        self.body = tk.Frame(self, bg=COLORS["surface"])

    def redraw(self):
        self.delete("all")
        width, height = self.box_size()
        round_rect(self, 0, 0, width - 1, height - 1, self.radius,
                   fill=COLORS["surface"], outline=COLORS["line"])
        pad = self.padding
        self.create_window(pad, pad, anchor="nw", window=self.body,
                           width=width - 2 * pad, height=height - 2 * pad)


# ---------- диалог поверх окна ----------
class Dialog(CanvasWidget):
    """Модальный диалог внутри окна: затемнённый слой и карточка с иконкой,
    заголовком, текстом и кнопками. Программу не блокирует: результат
    приходит через функции-обработчики кнопок."""

    # вид диалога: (цвет значка, иконка)
    KINDS = {
        "info": (COLORS["header"], draw_info),
        "success": (COLORS["income"], draw_check),
        "warning": (COLORS["amber"], draw_exclamation),
        "error": (COLORS["expense"], draw_cross),
        "danger": (COLORS["expense"], draw_trash),
    }
    CARD_WIDTH = 380

    def __init__(self, master, title, text, kind="info", buttons=None, on_close=None,
                 backdrop=()):
        super().__init__(master, bg=COLORS["scrim"])
        # backdrop: пары (виджет, цвет) — их силуэты рисуются на затемнении,
        # чтобы под диалогом угадывалось окно, а не пустой фон
        self.backdrop = backdrop
        self.title = title
        self.text = text
        self.kind = kind
        self.on_close = on_close
        # кнопки: список (подпись, стиль, функция); последняя — основная
        self.specs = buttons or [("Понятно", "primary", None)]
        self.buttons = []
        for index, (label, style, callback) in enumerate(self.specs):
            width = max(116, text_width(FONTS["text_bold"], label) + 40)
            # index=index запоминает номер кнопки внутри lambda
            button = CanvasButton(self, label, lambda index=index: self.press(index),
                                  style=style, width=width, height=40, bg=COLORS["surface"])
            self.buttons.append(button)
        try:
            self._previous_focus = master.focus_get()
        except (KeyError, tk.TclError):
            self._previous_focus = None
        self.place(x=0, y=0, relwidth=1, relheight=1)
        # у Canvas метод lift() поднимает фигуры, поэтому окно поднимаем через tk.Misc
        tk.Misc.tkraise(self)
        self.bind("<Escape>", lambda event: self.cancel())
        self.bind("<Return>", lambda event: self.confirm())
        self.bind("<KP_Enter>", lambda event: self.confirm())
        self.bind("<Tab>", lambda event: "break")   # фокус не уходит в поля под диалогом
        self.focus_set()

    def press(self, index):
        """Нажимает кнопку с номером index: закрывает диалог и вызывает её обработчик."""
        callback = self.specs[index][2]
        self.close()
        if callback:
            callback()

    def confirm(self):
        """Основная (последняя) кнопка — как нажатие Enter."""
        self.press(len(self.specs) - 1)

    def cancel(self):
        """Отмена — как нажатие Esc: закрыть, ничего не делая."""
        self.close()

    def close(self):
        if not self.winfo_exists():
            return
        if self.on_close:
            self.on_close(self)
        previous = self._previous_focus
        self.destroy()
        if previous is not None and previous.winfo_exists():
            previous.focus_set()

    def _draw_backdrop(self):
        """Тусклые силуэты частей окна (шапки, карточек) под диалогом."""
        for widget, color in self.backdrop:
            x = widget.winfo_rootx() - self.winfo_rootx()
            y = widget.winfo_rooty() - self.winfo_rooty()
            radius = 0 if isinstance(widget, tk.Frame) else 14
            round_rect(self, x, y, x + widget.winfo_width(), y + widget.winfo_height(), radius,
                       fill=mix(color, COLORS["scrim"], 0.72))

    def redraw(self):
        self.delete("all")
        width, height = self.box_size()
        color, icon = self.KINDS.get(self.kind, self.KINDS["info"])
        card_w = self.CARD_WIDTH
        # сначала пишем текст, чтобы узнать его высоту
        message = self.create_text(0, 0, anchor="n", text=self.text, width=card_w - 64,
                                   justify="center", fill=COLORS["muted"], font=FONTS["text"])
        top, bottom = self.bbox(message)[1], self.bbox(message)[3]
        card_h = 28 + 56 + 18 + 22 + 10 + (bottom - top) + 26 + 40 + 26
        x1, y1 = (width - card_w) / 2, max(10, (height - card_h) / 2)
        x2, y2 = x1 + card_w, y1 + card_h
        self._draw_backdrop()
        round_rect(self, x1, y1, x2, y2, 16, fill=COLORS["surface"])
        cx, badge_y = width / 2, y1 + 28 + 28
        self.create_oval(cx - 28, badge_y - 28, cx + 28, badge_y + 28,
                         fill=mix(color, COLORS["surface"], 0.8), outline="")
        self.create_oval(cx - 19, badge_y - 19, cx + 19, badge_y + 19, fill=color, outline="")
        icon(self, cx, badge_y, 20, COLORS["surface"])
        title_y = badge_y + 28 + 18 + 11
        self.create_text(cx, title_y, fill=COLORS["ink"], font=FONTS["title"],
                         text=fit_text(FONTS["title"], self.title, card_w - 48))
        self.coords(message, cx, title_y + 11 + 10)
        self.tag_raise(message)
        # кнопки в ряд по центру
        widths = [int(button.cget("width")) for button in self.buttons]
        x = cx - (sum(widths) + 10 * (len(widths) - 1)) / 2
        for button, button_w in zip(self.buttons, widths):
            self.create_window(x, y2 - 26, anchor="sw", window=button)
            x += button_w + 10


# ---------- блок «значок + подпись + сумма» ----------
def make_stat(parent, caption, icon, icon_color, bg, caption_fg, value_fg, value_font):
    """Показатель в шапке и в отчёте: круглый значок со стрелкой, подпись
    и сумма. Возвращает рамку; подпись и сумма доступны как
    box.caption_label и box.value_label (обе tk.Label)."""
    box = tk.Frame(parent, bg=bg)
    badge = tk.Canvas(box, width=22, height=22, bg=bg, highlightthickness=0, bd=0)
    badge.create_oval(1, 1, 21, 21, fill=icon_color, outline="")
    icon(badge, 11, 11, 12, "#FFFFFF")
    badge.grid(row=0, column=0, padx=(0, 7), sticky="w")
    caption_label = tk.Label(box, text=caption, font=FONTS["label"], bg=bg, fg=caption_fg)
    caption_label.grid(row=0, column=1, sticky="w")
    value_label = tk.Label(box, text="", font=value_font, bg=bg, fg=value_fg)
    value_label.grid(row=1, column=0, columnspan=2, sticky="w")
    box.columnconfigure(1, weight=1)   # лишняя ширина уходит подписи, а не значку
    box.caption_label = caption_label
    box.value_label = value_label
    return box
