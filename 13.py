# @title IP-адреса и маски
# @summary Шаблоны для задач про сети, маски и адреса узлов.
# @tag ipaddress, сети, маски

# @warning ! Шаблон не проверялся на практике

# @section Максимальный адрес
from ipaddress import *

net = ip_network('143.130.12.8/255.255.248.0', False)
print(net[-2])  # если просят максимальный IP-адрес

# @section Подбор маски
# Если в маске, например, 15 единиц
for mask in range(0, 33):  # 32 — максимум символов в маске
    net = ip_network(f'143.130.12.8/{mask}', False)
    k = 0
    for ip in net:
        ip2 = bin(int(ip))[2:].zfill(32)  # перевели IP в двоичную запись
        if ip2.count('1') == 10:
            k += 1
    if k == 15:
        print(mask)

# @section Сумма октетов
net = ip_network('143.130.12.8/255.255.248.0', False)
for ip in net.hosts():
    octs = [int(octet) for octet in str(ip).split('.')]
    for o in octs:
        if o == sum(octs) - o:
            print(ip)
            break
