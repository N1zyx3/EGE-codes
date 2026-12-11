# @title Позиционные системы счисления
# @summary Шаблон для задач со степенями, цифрами и количеством нулей.
# @tag системы_счисления, степени, цифры

# @warning ! Шаблон не проверялся на практике

# @section Шаблон
def f(n):
    ans = []
    while n > 0:
        ans.append(n % 3)
        n = n // 3
    return ans

for x in range(1, 2031):
    n = 3**100 - x
    n3 = f(n)
    if n3.count(0) == 1:
        print(x)
