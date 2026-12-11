# @title Рекурсия
# @summary Шаблоны для рекурсивных функций и пересчёта по массивам.
# @tag рекурсия, функции, массивы

# @warning ! Шаблон не проверялся на практике
# @note
# Если возникает ошибка `RecursionError`, считайте вручную.
# Если считает долго, добавьте `from functools import lru_cache` и напишите
# `@lru_cache(None)` перед каждым `def`.
# @end

# @section Одна функция
import sys

sys.setrecursionlimit(10**6)
def f(n):
    if n == 1:
        return 1
    if n > 1:
        return f(n - 1) + n

print(f(20))

# @section Две функции
g = [0] * 1000000
for n in range(1, 1000):  # число из задания
    if n < 10:
        g[n] = 2 * n

f = [0] * 1000000
for n in range(1, 1000):
    f[n] = 2 * (g[n - 3] + 8)

print(f[100])  # число из задания
