# @title Истинность логического выражения
# @tag логическое_выражение, делимость, побитовые операции

# @warning Если цифры в выражении большие, то код будет считать долго. Изучайте решение вручную!

# @note
# Число 0 — неотрицательно и ненатурально. Это учитывается в циклах для правильного решения.
# Читайте условие.
# @end

# @section Стандартный тип
def f(x,y):
    return (x*y<a) or (y>x) or (x>=8)
d=[a for a in range(200) if all(f(x, y)==1 for x in range(0, 1000) for y in range(0, 1000))] # См. примечание
print(min(d)) # См. какое число нужно в ответе

# @section Побитовая конъюнкция
def f(x, a):
    return ((x & 51) == 0) or (((x & 42) == 0) <= ((x & a) != 0))
d=[a for a in range(200) if all(f(x, a)==1 for x in range(1000))] # См. примечание
print(min(d)) # См. какое число нужно в ответе

# @section Отрезки
p=[i for i in range(25, 65)]
q=[i for i in range(40, 116)]
a=[]
for x in range(150):
    if (x not in p) or (x not in q) or (x in a)==0:
        a.append(x)
print(a[-1] - a[0])