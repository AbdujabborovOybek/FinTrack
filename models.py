"""Модели данных FinTrack: операции (доход и расход) и функции разбора ввода."""

import math
from abc import ABC, abstractmethod
from datetime import date, datetime

DATE_FORMAT = "%d.%m.%Y"   # формат даты, который видит пользователь
CURRENCY = "₽"


def parse_date(text):
    """Превращает строку ДД.ММ.ГГГГ в date. При ошибке бросает ValueError."""
    try:
        return datetime.strptime(str(text).strip(), DATE_FORMAT).date()
    except ValueError:
        raise ValueError("Дата должна быть в формате ДД.ММ.ГГГГ (например, 25.11.2026).")


def format_date(value):
    """date -> строка ДД.ММ.ГГГГ."""
    return value.strftime(DATE_FORMAT)


def parse_amount(value):
    """Превращает ввод пользователя в положительное число (2 знака после запятой)."""
    if isinstance(value, str):
        value = value.replace(" ", "").replace(" ", "").replace(",", ".")
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise ValueError("Сумма должна быть числом.")
    if math.isnan(number) or math.isinf(number):
        raise ValueError("Сумма должна быть числом.")
    number = round(number, 2)
    if number <= 0:
        raise ValueError("Сумма должна быть больше нуля.")
    return number


def format_money(value):
    """1234.5 -> '1 234,50 ₽'."""
    text = f"{value:,.2f}".replace(",", " ").replace(".", ",")
    return f"{text} {CURRENCY}"


class Transaction(ABC):
    """Абстрактная финансовая операция. Общие данные хранит сама,
    а то, чем доход отличается от расхода, оставляет подклассам."""

    KIND = ""  # код типа для файла и фильтров (задаётся в подклассах)

    def __init__(self, amount, category, tx_date, comment=""):
        self._amount = parse_amount(amount)
        self._category = self._check_category(category)
        self._date = tx_date
        self._comment = str(comment).strip()

    @staticmethod
    def _check_category(category):
        category = str(category).strip()
        if not category:
            raise ValueError("Выберите категорию.")
        return category

    # --- свойства (доступ к защищённым атрибутам) ---
    @property
    def amount(self):
        return self._amount

    @amount.setter
    def amount(self, value):
        self._amount = parse_amount(value)   # проверка суммы всегда в модели

    @property
    def category(self):
        return self._category

    @property
    def date(self):
        return self._date

    @property
    def comment(self):
        return self._comment

    @property
    def kind(self):
        return self.KIND

    # --- то, что зависит от типа операции (полиморфизм) ---
    @abstractmethod
    def signed_amount(self):
        """Сумма со знаком: доход плюс, расход минус."""

    @classmethod
    @abstractmethod
    def kind_name(cls):
        """Название типа для пользователя."""

    @classmethod
    @abstractmethod
    def categories(cls):
        """Список категорий, доступных для этого типа."""

    # --- общие методы ---
    def month_key(self):
        """Месяц операции в виде 'ММ.ГГГГ' (для фильтра)."""
        return self._date.strftime("%m.%Y")

    def to_dict(self):
        return {
            "type": self.KIND,
            "amount": self._amount,
            "category": self._category,
            "date": self._date.isoformat(),
            "comment": self._comment,
        }

    def __repr__(self):
        return f"{self.kind_name()}({self._amount}, {self._category!r}, {format_date(self._date)})"


class Income(Transaction):
    """Доход."""

    KIND = "income"

    def signed_amount(self):
        return self._amount

    @classmethod
    def kind_name(cls):
        return "Доход"

    @classmethod
    def categories(cls):
        return ["Стипендия", "Зарплата", "Подработка", "Подарок", "Другое"]


class Expense(Transaction):
    """Расход."""

    KIND = "expense"

    def signed_amount(self):
        return -self._amount

    @classmethod
    def kind_name(cls):
        return "Расход"

    @classmethod
    def categories(cls):
        return ["Продукты", "Транспорт", "Кафе", "Связь", "Учебники",
                "Развлечения", "Одежда", "Здоровье", "Другое"]


# Справочник типов: код -> класс
TYPES = {Income.KIND: Income, Expense.KIND: Expense}


def create_transaction(kind, amount, category, date_str, comment=""):
    """Создаёт операцию по данным из формы. Бросает ValueError при неверных данных."""
    cls = TYPES.get(kind)
    if cls is None:
        raise ValueError("Неизвестный тип операции.")
    tx_date = date_str if isinstance(date_str, date) else parse_date(date_str)
    return cls(amount, category, tx_date, comment)


def transaction_from_dict(data):
    """Создаёт операцию из словаря, прочитанного из JSON."""
    cls = TYPES[data["type"]]
    return cls(data["amount"], data["category"],
               date.fromisoformat(data["date"]), data.get("comment", ""))
