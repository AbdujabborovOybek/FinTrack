"""Бизнес-логика: кошелёк с операциями, суммы, фильтры. Без tkinter."""


class Wallet:
    """Хранит операции в памяти и считает по ним статистику.
    Сохранение в файл поручает объекту storage."""

    def __init__(self, storage):
        self._storage = storage
        self._transactions = storage.load()

    @property
    def was_damaged(self):
        return self._storage.was_damaged

    @property
    def transactions(self):
        return list(self._transactions)   # копия, чтобы список нельзя было испортить снаружи

    def add(self, transaction):
        self._transactions.append(transaction)
        self._storage.save(self._transactions)

    def remove(self, transaction):
        self._transactions = [t for t in self._transactions if t is not transaction]
        self._storage.save(self._transactions)

    def select(self, month=None, kind=None):
        """Операции за месяц 'ММ.ГГГГ' и/или нужного типа, новые сверху."""
        found = [t for t in self._transactions
                 if (month is None or t.month_key() == month)
                 and (kind is None or t.kind == kind)]
        # reversed, чтобы при одинаковой дате свежедобавленные были выше
        return sorted(reversed(found), key=lambda t: t.date, reverse=True)

    def months(self):
        """Месяцы, в которых есть операции, от нового к старому."""
        keys = {t.month_key() for t in self._transactions}
        return sorted(keys, key=lambda m: (m[3:], m[:2]), reverse=True)

    def balance(self, items=None):
        """Баланс: сумма signed_amount() всех операций (полиморфизм)."""
        items = self._transactions if items is None else items
        return round(sum(t.signed_amount() for t in items), 2)

    def total(self, kind, items=None):
        """Сумма всех операций одного типа."""
        items = self._transactions if items is None else items
        return round(sum(t.amount for t in items if t.kind == kind), 2)

    def expenses_by_category(self, items=None):
        """Словарь {категория: сумма расходов}."""
        items = self._transactions if items is None else items
        result = {}
        for t in items:
            if t.kind == "expense":
                result[t.category] = round(result.get(t.category, 0) + t.amount, 2)
        return result
