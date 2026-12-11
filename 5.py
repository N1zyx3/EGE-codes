# @title Анализ алгоритма (перевод в систему счисления)
# @summary Шаблон для задач, где к числу дописывают цифры в другой системе счисления.
# @tag системы_счисления, алгоритмы, циклы

# @warning ! Шаблон не проверялся на практике

# @section Шаблон
def f(x, d):
    ans = ''
    while x > 0:
        ans = ans + str(x % d)
        x = x // d
    return ans[::-1]

m = []
for n in range(2, 1000000):
    n3 = f(n, 3)  # перевели в троичную систему
    if n % 3 == 0:
        n3 = n3 + n3[-2:]
    else:
        s = n3.count('1') + n3.count('2') * 2
        s3 = f(s, 3)
        n3 = n3 + s3
    r = int(n3, 3)
    if r > 220:
        m.append(r)

print(min(m))
