# @title Таблицы истинности логических выражений
# @tag таблица_истинности, логическое_выражение

# @section Стандартный шаблон
print('x y z w')
from itertools import *
for x, y, z, w in product([0, 1], repeat = 4):
    if (y <= x) and (not z) and w:
        print(x, y, z, w, 1)
    else:
        print(x, y, z, w, 0)

# @section Продвинутый вариант с вставкой таблицы
from itertools import product, permutations

def f(x, y, z, w):
  return (x or not y) and not (y == z) and not w

for a1, a2, a3, a4, a5 in product([0, 1], repeat=5):
  t = [
      (0, a1, a2, 0),
      (a3, 1, 0, a4),
      (1, 0, a5, 1)
  ]

  if len(t) == len(set(t)):
    for p in permutations('xyzw'):
      if [f(**dict(zip(p, r))) for r in t] == 1:
        print(''.join(p))