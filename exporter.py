"""Экспорт списка операций в CSV-файл."""

import csv

from models import format_date


class CsvExporter:
    """Сохраняет операции в CSV, который открывается в Excel."""

    HEADER = ["Дата", "Тип", "Категория", "Сумма", "Комментарий"]

    def export(self, transactions, path):
        # utf-8-sig: Excel правильно показывает русский текст; ';' — разделитель для русской локали
        with open(path, "w", encoding="utf-8-sig", newline="") as file:
            writer = csv.writer(file, delimiter=";")
            writer.writerow(self.HEADER)
            for t in transactions:
                amount = f"{t.signed_amount():.2f}".replace(".", ",")
                writer.writerow([format_date(t.date), t.kind_name(),
                                 t.category, amount, t.comment])
