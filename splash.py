"""Анимированная заставка FinTrack.

Монеты падают и складываются в три растущих столбика, столбики превращаются
в логотип (янтарный квадрат с тремя тёмными столбиками), появляется надпись
FinTrack, а затем зелёный фон сжимается в шапку главного окна.

Кадр зависит только от времени t (метод render), поэтому анимацию можно
и проигрывать (60 кадров в секунду через root.after), и показать любой её кадр.
Щелчок или любая клавиша пропускают заставку.
"""

import time
import tkinter as tk

from icons import draw_logo, round_rect
from sounds import COIN_DELAY, COIN_FALL
from widgets import COLORS, FONTS, CanvasWidget, mix

DURATION = 2.45          # секунды
FRAME_MS = 16            # примерно 60 кадров в секунду
COLUMNS = (3, 5, 7)      # монет в каждом столбике (всего 15, как в sounds.COIN_COUNT)
COLUMN_GAP = 64          # расстояние между столбиками монет
COIN_W, COIN_SIDE = 48, 9   # ширина монеты и толщина её ребра
LOGO_SIZE = 120          # размер логотипа в середине заставки
COIN_DARK = "#B9801F"    # ребро монеты
COIN_LIGHT = "#F6D08A"   # блик на монете


def progress(t, start, end):
    """Доля пройденного отрезка [start, end] (от 0 до 1)."""
    return max(0.0, min(1.0, (t - start) / (end - start)))


def ease_out(p):
    return 1 - (1 - p) ** 3


def ease_in_out(p):
    return 3 * p * p - 2 * p * p * p


def lerp(a, b, p):
    """Значение между a и b: p=0 даёт a, p=1 даёт b."""
    return a + (b - a) * p


def coin_order():
    """В какой столбик падает каждая монета: по кругу, пока столбик не заполнен."""
    order, filled = [], [0] * len(COLUMNS)
    while len(order) < sum(COLUMNS):
        for column, need in enumerate(COLUMNS):
            if filled[column] < need:
                order.append((column, filled[column]))   # (столбик, этаж)
                filled[column] += 1
    return order


class Splash(CanvasWidget):
    """Заставка поверх главного окна. По окончании удаляет себя и вызывает on_done."""

    def __init__(self, root, on_done=None, sounds=None, app=None, autoplay=True):
        super().__init__(root, bg=COLORS["header"])
        self.root = root
        self.on_done = on_done
        self.sounds = sounds
        self.app = app               # нужен, чтобы заставка «влетела» точно в шапку
        self.order = coin_order()
        self._start = None
        self._job = None
        self.place(x=0, y=0, relwidth=1, relheight=1)
        tk.Misc.tkraise(self)        # у Canvas метод lift() поднимает фигуры, а не окно
        self.bind("<Button-1>", lambda event: self.finish())
        self.bind("<Key>", lambda event: self.finish())
        self.focus_set()
        if autoplay:
            self.start()

    # ---------- проигрывание ----------
    def start(self):
        self._start = time.perf_counter()
        if self.sounds:
            self.sounds.play("cascade")
        self._tick()

    def _tick(self):
        t = time.perf_counter() - self._start
        self.render(t)
        if t >= DURATION:
            self.finish()
        else:
            self._job = self.after(FRAME_MS, self._tick)

    def finish(self):
        """Конец заставки (или пропуск): убрать её и показать программу."""
        if not self.winfo_exists():
            return
        if self._job is not None:
            self.after_cancel(self._job)
            self._job = None
        self.destroy()
        if self.on_done:
            self.on_done()

    # ---------- рисование кадра ----------
    def render(self, t):
        """Рисует кадр для момента t (секунды от начала)."""
        self.delete("all")
        # размер берём у окна: при первом кадре холст ещё не успел растянуться
        width, height = self.root.winfo_width(), self.root.winfo_height()
        handoff = ease_in_out(progress(t, 2.0, DURATION))
        cy = height / 2 - 10
        logo_cx = self._logo_center_x(width)
        coins_cx = lerp(width / 2, logo_cx, ease_in_out(progress(t, 1.3, 1.75)))

        self._draw_band(width, height, handoff)
        morph = ease_in_out(progress(t, 1.3, 1.75))
        if handoff > 0:
            self._draw_final_logo(logo_cx, cy, handoff)
        else:
            square = ease_out(progress(t, 1.42, 1.8))
            if square > 0:
                size = LOGO_SIZE * square
                round_rect(self, logo_cx - size / 2, cy - size / 2, logo_cx + size / 2,
                           cy + size / 2, size / 4, fill=COLORS["amber"])
            if morph > 0:
                self._draw_bars(coins_cx, logo_cx, cy, morph)
            else:
                self._draw_coins(t, coins_cx, cy)
        self._draw_wordmark(logo_cx, cy, progress(t, 1.6, 2.0), handoff)

    def _logo_center_x(self, width):
        """Логотип и надпись вместе стоят по центру окна."""
        title_w = self._text_width(-46, "FinTrack")
        group = LOGO_SIZE + 26 + title_w
        return width / 2 - group / 2 + LOGO_SIZE / 2

    def _text_width(self, size, text):
        item = self.create_text(0, -100, text=text, font=(FONTS["heading"][0], size, "bold"))
        x1, _, x2, _ = self.bbox(item)
        self.delete(item)
        return x2 - x1

    def _draw_band(self, width, height, handoff):
        """В конце зелёный фон сжимается до высоты шапки, а снизу проступают карточки."""
        if handoff <= 0:
            return
        target = self.app.header.winfo_height() if self.app else 0
        bottom = lerp(height, target, handoff)
        self.create_rectangle(0, bottom, width, height, fill=COLORS["bg"], outline="")
        if self.app:
            for widget in (self.app.form, self.app.history_card):
                x, y = self._position(widget)
                round_rect(self, x, max(y, bottom), x + widget.winfo_width(),
                           y + widget.winfo_height(), 14,
                           fill=mix(COLORS["bg"], COLORS["surface"], handoff))

    def _position(self, widget):
        """Координаты виджета главного окна относительно заставки."""
        return widget.winfo_rootx() - self.winfo_rootx(), widget.winfo_rooty() - self.winfo_rooty()

    # --- монеты ---
    def _column_x(self, center, column):
        return center + (column - 1) * COLUMN_GAP

    def _base_y(self, cy):
        return cy + 44

    def _draw_coins(self, t, center, cy):
        base = self._base_y(cy)
        for index, (column, level) in enumerate(self.order):
            fall = progress(t, index * COIN_DELAY, index * COIN_DELAY + COIN_FALL)
            if fall <= 0:
                continue
            x = self._column_x(center, column)
            y = base - level * COIN_SIDE
            if fall >= 1:
                self._draw_coin_slice(x, y)
            else:
                # падение с ускорением, как под действием тяжести
                self._draw_coin_face(x, lerp(-40, y - 6, fall * fall))

    def _draw_coin_slice(self, x, y):
        """Монета в стопке (вид немного сверху): ребро и верхний овал."""
        half = COIN_W / 2
        self.create_oval(x - half, y + COIN_SIDE - 6, x + half, y + COIN_SIDE + 6,
                         fill=COIN_DARK, outline="")
        self.create_rectangle(x - half, y, x + half, y + COIN_SIDE, fill=COIN_DARK, outline="")
        self.create_oval(x - half, y - 6, x + half, y + 6, fill=COLORS["amber"],
                         outline=COIN_LIGHT, width=1.5)

    def _draw_coin_face(self, x, y):
        """Падающая монета анфас со знаком рубля."""
        self.create_oval(x - 21, y - 21, x + 21, y + 21, fill=COLORS["amber"],
                         outline=COIN_DARK, width=3)
        self.create_oval(x - 15, y - 15, x + 15, y + 15, outline=COIN_LIGHT, width=1.5)
        self.create_text(x, y + 1, text="₽", fill="#8A5A12", font=(FONTS["money"][0], -22, "bold"))

    # --- превращение столбиков в логотип ---
    def _bar_box(self, logo_cx, cy, column):
        """Столбик логотипа: те же пропорции, что в icons.draw_logo."""
        unit = LOGO_SIZE / 20
        x = logo_cx + (column - 1) * 5 * unit
        top = cy + (1.5, -1.5, -5)[column] * unit - 1.6 * unit
        return x - 1.6 * unit, top, x + 1.6 * unit, cy + 6.6 * unit

    def _draw_bars(self, coins_cx, logo_cx, cy, p):
        base = self._base_y(cy)
        color = mix(COLORS["amber"], COLORS["header"], p)
        for column, count in enumerate(COLUMNS):
            x = self._column_x(coins_cx, column)
            stack = (x - COIN_W / 2, base - (count - 1) * COIN_SIDE - 6,
                     x + COIN_W / 2, base + COIN_SIDE + 6)
            bar = self._bar_box(logo_cx, cy, column)
            box = [lerp(a, b, p) for a, b in zip(stack, bar)]
            round_rect(self, *box, lerp(8, LOGO_SIZE / 20 * 1.6, p), fill=color)

    def _draw_final_logo(self, logo_cx, cy, handoff):
        """Готовый логотип летит в шапку и уменьшается до её размера."""
        x, y, size = logo_cx, cy, LOGO_SIZE
        if self.app:
            tx, ty = self._position(self.app.logo)
            x, y, size = lerp(logo_cx, tx + 21, handoff), lerp(cy, ty + 21, handoff), lerp(LOGO_SIZE, 40, handoff)
        draw_logo(self, x, y, size, COLORS["header"], COLORS["amber"])

    # --- надпись ---
    def _draw_wordmark(self, logo_cx, cy, appear, handoff):
        if appear <= 0:
            return
        family = FONTS["heading"][0]
        title_x = logo_cx + LOGO_SIZE / 2 + 26 + 16 * (1 - ease_out(appear))
        title_y, tagline_y = cy - 16, cy + 26
        title_size, tagline_size = 46, 16
        if handoff > 0 and self.app:
            bx, by = self._position(self.app.brand_label)
            gx, gy = self._position(self.app.tagline_label)
            title_x = lerp(title_x, bx + 1, handoff)
            title_y = lerp(title_y, by + self.app.brand_label.winfo_height() / 2, handoff)
            tagline_y = lerp(tagline_y, gy + self.app.tagline_label.winfo_height() / 2, handoff)
            title_size = round(lerp(46, 22, handoff))
            tagline_size = round(lerp(16, 12, handoff))
        self.create_text(title_x, title_y, anchor="w", text="FinTrack",
                         fill=mix(COLORS["header"], "#FFFFFF", appear),
                         font=(family, -title_size, "bold"))
        self.create_text(title_x + 2, tagline_y, anchor="w", text="учёт доходов и расходов",
                         fill=mix(COLORS["header"], "#9DB9B1", appear),
                         font=(FONTS["label"][0], -tagline_size))


def show_splash(root, on_done, sounds=None, app=None):
    """Показывает заставку в окне root; по окончании вызывает on_done()."""
    root.update_idletasks()     # чтобы были известны размеры окна и шапки
    return Splash(root, on_done, sounds, app)
