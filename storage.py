"""Хранилище данных: единственный класс, который работает с файлом transactions.json."""

import json
import os

from models import transaction_from_dict


class TransactionStorage:
    """Читает и записывает список операций в JSON-файл рядом со скриптом."""

    FILE_NAME = "transactions.json"

    def __init__(self, path=None):
        if path is None:
            folder = os.path.dirname(os.path.abspath(__file__))
            path = os.path.join(folder, self.FILE_NAME)
        self._path = path
        self._was_damaged = False

    @property
    def path(self):
        return self._path

    @property
    def was_damaged(self):
        """True, если при последней загрузке файл оказался повреждён."""
        return self._was_damaged

    def load(self):
        """Возвращает список операций. Никогда не падает: при ошибке вернёт []."""
        self._was_damaged = False
        if not os.path.exists(self._path):
            return []
        try:
            with open(self._path, encoding="utf-8") as file:
                raw = json.load(file)
            if not isinstance(raw, list):
                raise ValueError("ожидался список")
        except (OSError, ValueError):
            self._mark_damaged()
            return []

        transactions = []
        for item in raw:
            try:
                transactions.append(transaction_from_dict(item))
            except (KeyError, TypeError, ValueError, AttributeError):
                self._mark_damaged()   # плохую запись пропускаем, остальные читаем
        return transactions

    def save(self, transactions):
        """Записывает все операции. Сначала во временный файл, чтобы не потерять данные."""
        data = [t.to_dict() for t in transactions]
        temp_path = self._path + ".tmp"
        with open(temp_path, "w", encoding="utf-8") as file:
            json.dump(data, file, ensure_ascii=False, indent=2)
        os.replace(temp_path, self._path)

    def _mark_damaged(self):
        """Запоминает, что файл плохой, и оставляет его копию (.bad) на всякий случай."""
        self._was_damaged = True
        try:
            if os.path.exists(self._path):
                os.replace(self._path, self._path + ".bad")
        except OSError:
            pass
