"""Окно отчёта: расходы по категориям, кольцевая диаграмма и итоги периода."""

import tkinter as tk

from charts import PieChart
from icons import draw_arrow_down, draw_arrow_up, draw_logo, draw_wallet
from widgets import (ALL, COLORS, FONTS, Card, MonthSwitcher, fit_font, make_stat, money_text,
                     month_caption)


class ReportWindow(tk.Toplevel):
    """Отчёт за выбранный месяц. Данные берёт у кошелька, сам ничего не меняет."""

    WIDTH, HEIGHT = 820, 600

    def __init__(self, parent, wallet, month=None):
        super().__init__(parent, bg=COLORS["bg"])
        self.title("Отчёт по расходам")
        x = parent.winfo_rootx() + (parent.winfo_width() - self.WIDTH) // 2
        y = parent.winfo_rooty() + (parent.winfo_height() - self.HEIGHT) // 2
        self.geometry(f"{self.WIDTH}x{self.HEIGHT}+{max(x, 0)}+{max(y, 0)}")
        self.minsize(self.WIDTH, self.HEIGHT)
        self._wallet = wallet
        self.month_var = tk.StringVar(value=month or ALL)
        self._build()
        self.bind("<Escape>", lambda event: self.destroy())
        self.refresh()

    def _build(self):
        top = tk.Frame(self, bg=COLORS["bg"], padx=26, pady=20)
        top.pack(fill="x")
        logo = tk.Canvas(top, width=40, height=40, bg=COLORS["bg"], highlightthickness=0, bd=0)
        draw_logo(logo, 20, 20, 38, COLORS["header"], COLORS["amber"])
        logo.pack(side="left", padx=(0, 12))
        titles = tk.Frame(top, bg=COLORS["bg"])
        titles.pack(side="left")
        tk.Label(titles, text="Отчёт по расходам", font=FONTS["heading"], bg=COLORS["bg"],
                 fg=COLORS["ink"]).pack(anchor="w")
        self.subtitle_label = tk.Label(titles, font=FONTS["text"], bg=COLORS["bg"],
                                       fg=COLORS["muted"])
        self.subtitle_label.pack(anchor="w")
        self.month_switch = MonthSwitcher(top, self.month_var, command=self.refresh,
                                          fill=COLORS["surface"])
        self.month_switch.set_values(self._wallet.months())
        self.month_switch.pack(side="right")

        # три итога периода
        figures = tk.Frame(self, bg=COLORS["bg"], padx=26)
        figures.pack(fill="x", pady=(0, 16))
        stats = []
        for caption, icon, color in (("Доходы", draw_arrow_up, COLORS["income"]),
                                     ("Расходы", draw_arrow_down, COLORS["expense"]),
                                     ("Остаток", draw_wallet, COLORS["header"])):
            stat = make_stat(figures, caption, icon, color, COLORS["bg"], COLORS["muted"],
                             COLORS["ink"], FONTS["money_l"])
            stat.pack(side="left", padx=(0, 48))
            stats.append(stat)
        self.income_label, self.expense_label, self.rest_label = [s.value_label for s in stats]

        card = Card(self, padding=22)
        card.pack(fill="both", expand=True, padx=26, pady=(0, 24))
        self.chart = PieChart(card.body)
        self.chart.pack(fill="both", expand=True)

    def refresh(self):
        """Пересчитывает итоги и диаграмму для выбранного месяца."""
        month = None if self.month_var.get() == ALL else self.month_var.get()
        items = self._wallet.select(month=month)
        by_category = self._wallet.expenses_by_category(items)
        income = self._wallet.total("income", items)
        expense = sum(by_category.values())

        self.subtitle_label.config(text=f"Куда ушли деньги {month_caption(self.month_var.get())}")
        rest = income - expense
        for label, value in ((self.income_label, income), (self.expense_label, expense),
                             (self.rest_label, rest)):
            text = money_text(value)
            label.config(text=text, font=fit_font(FONTS["money_l"], text, 190))
        self.rest_label.config(fg=COLORS["income"] if rest >= 0 else COLORS["expense"])
        self.chart.draw(by_category)
