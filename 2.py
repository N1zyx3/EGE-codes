# @title Таблицы истинности логических выражений
# @tag таблица_истинности, логическое_выражение

# @section Шаблон
print('x y z w')
from itertools import *
for x, y, z, w in product([0, 1], repeat = 4):
    if (y <= x) and (not z) and w:
        print(x, y, z, w, 1)
    else:
        print(x, y, z, w, 0)

# Продвинутый вариант
print("soon / скоро")

# @section Перебор вложенными циклами
print('x y w z')
for x in range(2):
    for y in range(2):
        for w in range(2):
            for z in range(2):
                if x and ((w <= z) == y):
                    print(x, y, w, z)