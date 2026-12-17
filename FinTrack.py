"""FinTrack — учёт личных доходов и расходов. Запуск: python FinTrack.py"""

import tkinter as tk
from datetime import date
from tkinter import filedialog   # только системное окно «Сохранить как» для CSV

from budget import Wallet
from exporter import CsvExporter
from forms import TransactionForm
from history import HistoryTable
from icons import (draw_arrow_down, draw_arrow_up, draw_download, draw_logo, draw_pie,
                   draw_sound_off, draw_sound_on, round_rect)
from models import create_transaction, format_money
from report import ReportWindow
from sounds import SoundPlayer
from splash import show_splash
from storage import TransactionStorage
from widgets import (ALL, COLORS, FONTS, Card, CanvasButton, Dialog, IconButton, MonthSwitcher,
                     SegmentedControl, fit_font, init_fonts, make_stat, money_text,
                     month_caption)

# подписи фильтра по типу -> код типа (None = без фильтра)
KIND_FILTER = {ALL: None, "Доходы": "income", "Расходы": "expense"}


def plural_operations(count):
    """1 операция, 2 операции, 5 операций."""
    if count % 10 == 1 and count % 100 != 11:
        word = "операция"
    elif 2 <= count % 10 <= 4 and not 12 <= count % 100 <= 14:
        word = "операции"
    else:
        word = "операций"
    return f"{count} {word}"


class FinTrackApp:
    """Главное окно: собирает части интерфейса и связывает их с кошельком."""

    WIDTH, HEIGHT = 1000, 660

    def __init__(self, root, storage=None, sound=True):
        self.root = root
        self.sounds = SoundPlayer(enabled=sound)
        self.wallet = Wallet(storage or TransactionStorage())
        self.exporter = CsvExporter()
        self.report_window = None
        self.dialog = None            # открытый диалог (None — диалога нет)

        root.title("FinTrack — учёт доходов и расходов")
        root.configure(bg=COLORS["bg"])
        init_fonts(root)
        self._center_window()

        self.month_var = tk.StringVar(value=ALL)
        self.kind_var = tk.StringVar(value=ALL)
        self._build_header()
        self._build_body()

        # по умолчанию показываем текущий месяц, если в нём есть операции
        current = date.today().strftime("%m.%Y")
        if current in self.wallet.months():
            self.month_var.set(current)
        self.refresh()
        self.form.amount_entry.focus_set()

        if self.wallet.was_damaged:   # предупреждение покажем уже после отрисовки
            root.after(200, self._warn_damaged)

    # ---------- построение интерфейса ----------
    def _center_window(self):
        x = (self.root.winfo_screenwidth() - self.WIDTH) // 2
        y = (self.root.winfo_screenheight() - self.HEIGHT) // 2
        self.root.geometry(f"{self.WIDTH}x{self.HEIGHT}+{max(x, 0)}+{max(y, 0)}")
        self.root.minsize(980, self.HEIGHT)

    def _build_header(self):
        """Тёмно-зелёная шапка: логотип, баланс, доходы и расходы, полоска пропорции."""
        bg = COLORS["header"]
        header = tk.Frame(self.root, bg=bg, padx=24, pady=18)
        header.pack(fill="x")
        self.header = header

        brand = tk.Frame(header, bg=bg)
        brand.pack(side="left", anchor="n")
        self.logo = tk.Canvas(brand, width=42, height=42, bg=bg, highlightthickness=0, bd=0)
        draw_logo(self.logo, 21, 21, 40, bg, COLORS["amber"])
        self.logo.pack(side="left", padx=(0, 12))
        names = tk.Frame(brand, bg=bg)
        names.pack(side="left")
        self.brand_label = tk.Label(names, text="FinTrack", font=FONTS["heading"], bg=bg,
                                    fg="#FFFFFF")
        self.brand_label.pack(anchor="w")
        self.tagline_label = tk.Label(names, text="учёт доходов и расходов", font=FONTS["label"],
                                      bg=bg, fg="#9DB9B1")
        self.tagline_label.pack(anchor="w")
        # выключатель звука: нарисованный динамик
        self.sound_button = IconButton(brand, draw_sound_on, self.toggle_sound, size=32,
                                       style="on_dark", bg=bg)
        self.sound_button.pack(side="left", padx=(14, 0), anchor="n", pady=(4, 0))

        stats = tk.Frame(header, bg=bg)
        stats.pack(side="right")
        figures = tk.Frame(stats, bg=bg)
        figures.pack(fill="x")

        balance_box = tk.Frame(figures, bg=bg)
        balance_box.pack(side="left", padx=(0, 32))
        tk.Label(balance_box, text="Баланс", font=FONTS["label"], bg=bg,
                 fg="#9DB9B1").pack(anchor="w")
        self.balance_label = tk.Label(balance_box, font=FONTS["money_xl"], bg=bg, fg="#FFFFFF")
        self.balance_label.pack(anchor="w")

        income = make_stat(figures, "Доходы", draw_arrow_up, "#2FA383", bg, "#9DB9B1",
                           "#8FE0C4", FONTS["money_l"])
        income.pack(side="left", padx=(0, 28), anchor="s", pady=(0, 3))
        expense = make_stat(figures, "Расходы", draw_arrow_down, COLORS["expense"], bg,
                            "#9DB9B1", "#F6A3AD", FONTS["money_l"])
        expense.pack(side="left", anchor="s", pady=(0, 3))
        self.income_label, self.expense_label = income.value_label, expense.value_label
        self.income_label.title_label = income.caption_label
        self.expense_label.title_label = expense.caption_label

        # полоска: какая часть оборота за период — доходы, а какая — расходы
        self.ratio_strip = tk.Canvas(stats, height=8, bg=bg, highlightthickness=0, bd=0)
        self.ratio_strip.pack(fill="x", pady=(10, 0))
        self.ratio_strip.bind("<Configure>", lambda event: self._draw_ratio())
        self._ratio = (0, 0)

    def _build_body(self):
        body = tk.Frame(self.root, bg=COLORS["bg"], padx=16, pady=16)
        body.pack(fill="both", expand=True)

        self.form = TransactionForm(body, self.add_transaction)
        self.form.pack(side="left", fill="y", padx=(0, 16))

        card = Card(body, width=560, padding=16)
        card.pack(side="left", fill="both", expand=True)
        self.history_card = card
        panel = card.body

        filters = tk.Frame(panel, bg=COLORS["surface"])
        filters.pack(fill="x")
        self.month_switch = MonthSwitcher(filters, self.month_var, command=self.refresh)
        self.month_switch.pack(side="left")
        self.kind_switch = SegmentedControl(
            filters, [(label, label) for label in KIND_FILTER], self.kind_var, width=270,
            height=38, accents={"Доходы": COLORS["income"], "Расходы": COLORS["expense"]},
            command=lambda value: self.refresh())
        self.kind_switch.pack(side="right")

        footer = tk.Frame(panel, bg=COLORS["surface"])
        footer.pack(side="bottom", fill="x")
        self.count_label = tk.Label(footer, font=FONTS["label"], bg=COLORS["surface"],
                                    fg=COLORS["muted"])
        self.count_label.pack(side="left")
        self.export_button = CanvasButton(footer, "Экспорт в CSV", self.export_csv,
                                          icon=draw_download, style="secondary")
        self.export_button.pack(side="right")
        self.report_button = CanvasButton(footer, "Отчёт", self.open_report, icon=draw_pie,
                                          style="secondary")
        self.report_button.pack(side="right", padx=(0, 8))

        self.history = HistoryTable(panel, on_delete=self.delete_selected)
        self.history.pack(fill="both", expand=True, pady=(12, 10))

        self.root.bind("<Escape>", self._on_escape)

    def toggle_sound(self):
        """Включает и выключает звук; значок динамика меняется."""
        muted = self.sounds.toggle_mute()
        self.sound_button.icon = draw_sound_off if muted else draw_sound_on
        self.sound_button.redraw()

    def _draw_ratio(self):
        """Полоска доходы/расходы в шапке."""
        strip = self.ratio_strip
        strip.delete("all")
        width = strip.winfo_width()
        income, expense = self._ratio
        round_rect(strip, 0, 0, width, 8, 4, fill="#2D514A")
        if income + expense <= 0:
            return
        split = width * income / (income + expense)
        if income > 0:
            round_rect(strip, 0, 0, max(split - 2, 8), 8, 4, fill="#35B48E")
        if expense > 0:
            round_rect(strip, min(split + 2, width - 8), 0, width, 8, 4, fill="#E0596B")

    # ---------- диалоги ----------
    def ask(self, title, text, on_yes, yes_text="Да", kind="danger"):
        """Вопрос с кнопками «Отмена» и yes_text. on_yes вызывается только при согласии."""
        yes_style = "danger" if kind == "danger" else "primary"
        return self._open_dialog(title, text, kind, [("Отмена", "secondary", None),
                                                     (yes_text, yes_style, on_yes)])

    def notify(self, title, text, kind="info"):
        """Сообщение с одной кнопкой. kind: info, success, warning, error."""
        return self._open_dialog(title, text, kind, [("Понятно", "primary", None)])

    def _open_dialog(self, title, text, kind, buttons):
        if self.dialog is not None:
            self.dialog.close()        # новый диалог заменяет старый
        backdrop = [(self.header, COLORS["header"]), (self.form, COLORS["surface"]),
                    (self.history_card, COLORS["surface"])]
        self.dialog = Dialog(self.root, title, text, kind, buttons,
                             on_close=self._dialog_closed, backdrop=backdrop)
        return self.dialog

    def _on_escape(self, event):
        """Esc закрывает открытый диалог."""
        if self.dialog is not None:
            self.dialog.cancel()

    def _dialog_closed(self, dialog):
        if self.dialog is dialog:
            self.dialog = None

    # ---------- фильтры ----------
    def _selected_month(self):
        value = self.month_var.get()
        return None if value == ALL else value

    def _selected_kind(self):
        return KIND_FILTER.get(self.kind_var.get())

    def set_month_filter(self, month):
        """month: 'ММ.ГГГГ' или 'Все'."""
        self.month_var.set(month)
        self.refresh()

    def set_kind_filter(self, label):
        """label: 'Все', 'Доходы' или 'Расходы'."""
        self.kind_var.set(label)
        self.refresh()

    def current_items(self):
        """Операции, подходящие под текущие фильтры."""
        return self.wallet.select(self._selected_month(), self._selected_kind())

    # ---------- обновление экрана ----------
    def refresh(self):
        months = self.wallet.months()
        if self.month_var.get() not in [ALL] + months:
            self.month_var.set(ALL)   # выбранного месяца больше нет
        self.month_switch.set_values(months)

        items = self.current_items()
        if not self.wallet.transactions:
            self.history.show(items, "Здесь пока пусто",
                              "Добавьте первую операцию в форме слева, "
                              "и она сразу появится в истории.")
        else:
            self.history.show(items, "Нет операций",
                              "За этот период таких операций нет. "
                              "Выберите другой месяц или тип.")
        self.count_label.config(text=plural_operations(len(items)))

        # крупные суммы не должны распирать шапку: при нехватке места шрифт мельче
        balance = self.wallet.balance()
        text = money_text(balance)
        self.balance_label.config(text=text, font=fit_font(FONTS["money_xl"], text, 250),
                                  fg="#FFFFFF" if balance >= 0 else "#F6A3AD")
        month_items = self.wallet.select(self._selected_month())
        period = month_caption(self.month_var.get())
        income = self.wallet.total("income", month_items)
        expense = self.wallet.total("expense", month_items)
        for label, value in ((self.income_label, income), (self.expense_label, expense)):
            text = format_money(value)
            label.config(text=text, font=fit_font(FONTS["money_l"], text, 160))
        self.income_label.title_label.config(text=f"Доходы {period}")
        self.expense_label.title_label.config(text=f"Расходы {period}")
        self._ratio = (income, expense)
        self._draw_ratio()

    # ---------- действия пользователя ----------
    def add_transaction(self, kind, amount, category, date_str, comment=""):
        """Создаёт и сохраняет операцию. Возвращает True, если всё прошло успешно."""
        try:
            transaction = create_transaction(kind, amount, category, date_str, comment)
        except ValueError as error:
            self.sounds.play("error")
            self.notify("Проверьте данные", str(error), "warning")
            return False
        try:
            self.wallet.add(transaction)
        except OSError as error:
            self.sounds.play("error")
            self.notify("Ошибка сохранения", f"Не удалось записать файл:\n{error}", "error")
            return False
        self.sounds.play(transaction.kind)      # "income" или "expense"

        # если новая операция скрыта фильтрами — сбрасываем их, чтобы пользователь её увидел
        if self._selected_month() not in (None, transaction.month_key()):
            self.month_var.set(transaction.month_key())
        if self._selected_kind() not in (None, transaction.kind):
            self.kind_var.set(ALL)
        self.refresh()
        return True

    def delete_selected(self):
        """Спрашивает подтверждение и удаляет выделенные операции.
        Возвращает True, если вопрос задан (удаление — после «Удалить»)."""
        selected = self.history.selected()
        if not selected:
            self.notify("Удаление", "Сначала выберите операцию в списке.")
            return False
        t = selected[0]
        text = (f"{t.category}, {format_money(t.amount)}.\n"
                "Операция исчезнет из истории и из файла.")
        self.ask("Удалить операцию?", text, lambda: self._delete(selected), yes_text="Удалить")
        return True

    def _delete(self, transactions):
        self.sounds.play("delete")
        try:
            for transaction in transactions:
                self.wallet.remove(transaction)
        except OSError as error:
            self.notify("Ошибка сохранения", f"Не удалось записать файл:\n{error}", "error")
        self.refresh()

    def open_report(self):
        """Открывает окно отчёта за выбранный месяц."""
        if self.report_window is not None and self.report_window.winfo_exists():
            self.report_window.destroy()
        self.report_window = ReportWindow(self.root, self.wallet, self._selected_month())
        return self.report_window

    def export_csv(self, path=None):
        """Сохраняет в CSV список, который сейчас виден в истории."""
        if path is None:
            path = filedialog.asksaveasfilename(
                parent=self.root, title="Экспорт в CSV", defaultextension=".csv",
                initialfile="fintrack.csv", filetypes=[("CSV-файлы", "*.csv")])
        if not path:
            return False   # пользователь отменил выбор файла
        try:
            self.exporter.export(self.current_items(), path)
        except OSError as error:
            self.notify("Ошибка экспорта", f"Не удалось сохранить файл:\n{error}", "error")
            return False
        self.sounds.play("export")
        self.notify("Экспорт готов", f"Файл сохранён:\n{path}", "success")
        return True

    def _warn_damaged(self):
        self.notify("Файл данных повреждён",
                    "Программа начала с пустого списка, а старый файл "
                    "сохранён рядом с расширением .bad.", "warning")


if __name__ == "__main__":
    # заставка показывается только при обычном запуске программы,
    # тесты и скрипты скриншотов создают FinTrackApp без неё
    main_root = tk.Tk()
    app = FinTrackApp(main_root)
    show_splash(main_root, app.form.amount_entry.focus_set, sounds=app.sounds, app=app)
    main_root.mainloop()
