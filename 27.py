# @title Кластеры точек
# @summary Шаблон для задания 27 с поиском центроидов кластеров.
# @tag кластеры, координаты, центроид

# @warning ! Шаблон не проверялся на практике

# @section Шаблон
from statistics import mean
from math import dist

def get(cluster):
    m = []
    for p in cluster:
        sm = sum(dist(p, q) for q in cluster)
        m.append([sm, p])
    return min(m)[1]  # если нужен антицентроид — max


# Разбиение на кластеры по условию
clusters = [[], [], []]
for p in open('27A.txt'):
    p = p.replace(',', '.')
    x, y = [float(c) for c in p.split()]
    if x < 0:
        clusters[0].append([x, y])
    if y > 0 and x > 0:
        clusters[1].append([x, y])
    if y < 0 and x > 0:
        clusters[2].append([x, y])

centroids = [get(cl) for cl in clusters]
px = mean(x for x, y in centroids) * 10000
py = mean(y for x, y in centroids) * 10000
print(int(px), int(py))
