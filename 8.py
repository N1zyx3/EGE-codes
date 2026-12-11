# @title Комбинаторика: слова и номера
# @summary Шаблоны перебора слов через `product` и определения номера комбинации.
# @tag комбинаторика, itertools, перебор

# @warning ! Шаблон не проверялся на практике
# @note Если буквы в слове не повторяются, используйте `permutations` вместо `product`.

# @section Количество подходящих слов
from itertools import product

k = 0
for w in product('...', repeat=5):  # замените алфавит и длину
    if w[0] != 'у' and 'а' not in w:
        k += 1
print(k)

# @section Номер комбинации
k = 0
ind = 0  # номер комбинации
for w in product('...', repeat=5):
    w = ''.join(w)  # превращаем в строку
    ind += 1
    if w[0] not in '...' and ind % 2 != 0:
        k += 1
print(k)
