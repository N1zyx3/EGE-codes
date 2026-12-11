# @title Исполнитель и лента
# @summary Шаблон для задания с автоматом, который заменяет символы на ленте.
# @tag автомат, лента, состояния

# @warning ! Шаблон не проверялся на практике

# @section Шаблон
lamb = ''  # пустая ячейка
lenta = [lamb] + ['2'] * 115 + ['0'] * 15 + ['1'] * 120 + [lamb]
state = 0  # текущее состояние (q)
i = 0  # стартовая позиция

while True:  # все правила берём из таблицы
    if state == 0:
        if lenta[i] == lamb:
            lenta[i] = lamb
            i += 1  # перемещаемся вправо
            state = 1
    if state == 1:
        if lenta[i] == '0':
            lenta[i] = '2'  # заменяем 0 на 2
            i += 1  # если в таблице влево, замените на i -= 1
            state = 1
        elif lenta[i] == '1':
            lenta[i] = '0'
            break
        elif lenta[i] == '2':
            lenta[i] = '1'
            i += 1
            state = 1

finish = ' '.join(lenta)
print(finish.count('1') + finish.count('2') * 2)
