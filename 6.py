# @title Черепаха
# @summary Шаблон для задания с исполнителем «Черепаха» и подсчётом точек.
# @tag черепаха, turtle, координаты

# @warning ! Шаблон не проверялся на практике

# @section Шаблон
from turtle import *

lt(90)
s = 10
screensize(1000, 1000)
tracer(0)
down()

for i in range(6):
    fd(33 * s)
    rt(90)
    fd(20 * s)
    rt(90)
    up()
    fd(3 * s)
    rt(90)
    fd(9 * s)
    lt(90)
    down()

for i in range(6):
    fd(24 * s)
    rt(90)
    fd(25 * s)
    rt(90)

up()
for x in range(-100, 100):
    for y in range(-100, 100):
        setpos(x * s, y * s)
        dot(4, 'red')

done()
