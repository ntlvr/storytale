"""Журнал мира в виде текста и его отпечаток.

Зачем: одно зерно обязано давать один и тот же мир. Чтобы это проверить, не нужно
хранить журнал целиком, достаточно сравнить отпечатки.
Кто зовёт: rounds/round233, rounds/round241, rounds/publish233, tests/test_vocations26.
"""
from hashlib import sha256
import json


def raw(w):
    """Вход: досчитанный мир. Выход: строки JSON, по одной на событие, с первого."""
    for e in w.log[1:]:
        yield json.dumps(vars(e),ensure_ascii=False,separators=(',',':'))


def digest(w):
    """Отпечаток журнала (sha256). Одинаков у двух миров, только если совпали все записи."""
    h=sha256()
    for line in raw(w):
        h.update((line+'\n').encode())
    return h.hexdigest()
