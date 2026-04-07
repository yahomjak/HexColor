"""
test_logic.py - Тесты игровой логики (без pygame)
"""

import sys
import math

# Мок для pygame (чтобы можно было импортировать модули)
class MockPygame:
    RESIZABLE = 0
    SRCALPHA = 0
    
    class time:
        @staticmethod
        def get_ticks():
            return 0
    
    class draw:
        @staticmethod
        def polygon(*args): pass
        
        @staticmethod
        def circle(*args): pass
        
        @staticmethod
        def line(*args): pass
        
        @staticmethod
        def rect(*args): pass
    
    class font:
        @staticmethod
        def SysFont(*args): return None
        @staticmethod
        def Font(*args): return None
    
    class Surface:
        def __init__(self, *args): pass
        def fill(self, *args): pass
        def blit(self, *args): pass
        def get_size(self): return (900, 700)

sys.modules['pygame'] = MockPygame()

# Теперь импортируем модули
from constants import (
    COLOR_MIXING,
    BASE_COLORS,
    MIXED_COLORS,
    MIN_CHAIN_SIZE,
    HEX_DIRECTIONS,
)
from hexgrid import HexGrid
from game_logic import GameLogic


def test_hex_grid_creation():
    """Тест создания гексагональной сетки."""
    print("Тест 1: Создание гексагональной сетки...")
    grid = HexGrid(side_length=6, hex_radius=30)
    
    # Проверяем количество ячеек (должно быть 91)
    total_cells = len(grid.cells)
    assert total_cells == 91, f"Ожидалось 91 ячейка, получено {total_cells}"
    
    # Проверяем, что все ячейки пустые
    empty_cells = len([c for c in grid.cells.values() if c is None])
    assert empty_cells == 91, f"Все ячейки должны быть пустыми, найдено {empty_cells}"
    
    print("  ✓ Сетка создана корректно")
    print(f"  ✓ Количество ячеек: {total_cells}")
    return True


def test_hex_neighbors():
    """Тест определения соседей."""
    print("\nТест 2: Определение соседей...")
    grid = HexGrid(side_length=6, hex_radius=30)
    
    # Центральный гексагон (0, 0) должен иметь 6 соседей
    neighbors = grid.get_neighbors(0, 0)
    assert len(neighbors) == 6, f"Центральный гексагон должен иметь 6 соседей, найдено {len(neighbors)}"
    
    # Проверяем конкретные координаты соседей
    expected_neighbors = [(1, 0), (1, -1), (0, -1), (-1, 0), (-1, 1), (0, 1)]
    for n in expected_neighbors:
        assert n in neighbors, f"Сосед {n} не найден"
    
    print("  ✓ Соседи определены корректно")
    print(f"  ✓ Соседи (0, 0): {neighbors}")
    return True


def test_spawn_and_logic():
    """Тест спавна и базовой логики."""
    print("\nТест 3: Игровая логика...")
    grid = HexGrid(side_length=6, hex_radius=30)
    logic = GameLogic(grid)
    
    # Проверяем начальное состояние
    assert logic.score == 0, "Начальный счёт должен быть 0"
    assert logic.round == 0, "Начальный раунд должен быть 0"
    assert not logic.game_over, "Игра не должна быть окончена"
    
    # Запускаем раунд
    logic.start_round()
    assert logic.round == 1, f"Раунд должен быть 1, сейчас {logic.round}"
    
    # Проверяем, что появилась хотя бы 1 фишка
    occupied = len(grid.get_occupied_cells())
    assert occupied >= 1, f"После раунда должна появиться хотя бы 1 фишка, найдено {occupied}"
    
    print("  ✓ Игровая логика работает")
    print(f"  ✓ Раунд: {logic.round}")
    print(f"  ✓ Занятых ячеек: {occupied}")
    return True


def test_color_mixing():
    """Тест смешения цветов."""
    print("\nТест 4: Смешение цветов...")
    grid = HexGrid(side_length=6, hex_radius=30)
    
    # Устанавливаем вручную базовые цвета рядом
    grid.set_cell_color(0, 0, 'red')
    grid.set_cell_color(1, 0, 'yellow')
    
    logic = GameLogic(grid)
    
    # Проверяем таблицу смешения
    assert frozenset({'red', 'yellow'}) in COLOR_MIXING, "red + yellow должен давать orange"
    assert COLOR_MIXING[frozenset({'red', 'yellow'})] == 'orange', "red + yellow = orange"
    assert COLOR_MIXING[frozenset({'red', 'blue'})] == 'purple', "red + blue = purple"
    assert COLOR_MIXING[frozenset({'yellow', 'blue'})] == 'green', "yellow + blue = green"
    
    print("  ✓ Таблица смешения корректна")
    print(f"  ✓ red + yellow = {COLOR_MIXING[frozenset({'red', 'yellow'})]}")
    print(f"  ✓ red + blue = {COLOR_MIXING[frozenset({'red', 'blue'})]}")
    print(f"  ✓ yellow + blue = {COLOR_MIXING[frozenset({'yellow', 'blue'})]}")
    return True


def test_chain_clearing():
    """Тест очистки цепочек."""
    print("\nТест 5: Очистка цепочек...")
    grid = HexGrid(side_length=6, hex_radius=30)
    logic = GameLogic(grid)
    
    # Создаём цепочку из 5 красных фишек (линейно)
    chain = [(0, 0), (1, 0), (2, 0), (-1, 0), (-2, 0)]
    for q, r in chain:
        grid.set_cell_color(q, r, 'red')
    
    # Проверяем поиск компонент
    components = logic._get_connected_components()
    assert len(components) == 1, f"Должна быть 1 компонента, найдено {len(components)}"
    assert len(components[0]) == 5, f"Размер компоненты должен быть 5, найден {len(components[0])}"
    
    # Проверяем очистку
    cleared = logic._check_and_clear_chains()
    assert len(cleared) == 5, f"Должно быть очищено 5 ячеек, очищено {len(cleared)}"
    assert logic.score == 5, f"Очки должны быть 5 (5 базовых * 1), сейчас {logic.score}"
    
    # Проверяем, что ячейки очищены
    for q, r in chain:
        assert grid.get_cell_color(q, r) is None, f"Ячейка ({q}, {r}) должна быть очищена"
    
    print("  ✓ Очистка цепочек работает")
    print(f"  ✓ Очищено ячеек: {len(cleared)}")
    print(f"  ✓ Начислено очков: {logic.score}")
    return True


def test_hex_coordinate_conversion():
    """Тест конвертации координат."""
    print("\nТест 6: Конвертация координат...")
    grid = HexGrid(side_length=6, hex_radius=30)
    
    # Проверяем, что центральный гексагон (0, 0) имеет координаты (0, 0)
    px, py = grid.hex_to_pixel(0, 0)
    assert px == 0 and py == 0, f"Центральный гексагон должен быть в (0, 0), сейчас ({px}, {py})"
    
    # Проверяем обратную конвертацию
    q, r = grid.pixel_to_hex(0, 0)
    assert q == 0 and r == 0, f"Обратная конвертация должна давать (0, 0), сейчас ({q}, {r})"
    
    # Проверяем соседний гексагон
    px, py = grid.hex_to_pixel(1, 0, 1.0)
    assert px > 0, "Гексагон (1, 0) должен быть правее центра"
    
    print("  ✓ Конвертация координат работает")
    print(f"  ✓ (0, 0) -> ({px:.2f}, {py:.2f})")
    return True


def test_game_over_condition():
    """Тест условия конца игры."""
    print("\nТест 7: Условие конца игры...")
    grid = HexGrid(side_length=6, hex_radius=30)
    logic = GameLogic(grid)
    
    # Заполняем все ячейки кроме 1
    cells = grid.get_all_cells()
    for i, (q, r) in enumerate(cells[:-1]):
        grid.set_cell_color(q, r, 'red' if i % 2 == 0 else 'blue')
    
    # Проверяем, что нельзя сделать ход
    can_move = logic.can_make_move()
    assert not can_move, "При 1 свободной ячейке ход невозможен"
    
    print("  ✓ Условие конца игры работает")
    print(f"  ✓ Свободных ячеек: {len(grid.get_free_cells())}")
    print(f"  ✓ Можно сделать ход: {can_move}")
    return True


def run_all_tests():
    """Запуск всех тестов."""
    print("=" * 60)
    print("ЗАПУСК ТЕСТОВ ИГРОВОЙ ЛОГИКИ")
    print("=" * 60)
    
    tests = [
        test_hex_grid_creation,
        test_hex_neighbors,
        test_spawn_and_logic,
        test_color_mixing,
        test_chain_clearing,
        test_hex_coordinate_conversion,
        test_game_over_condition,
    ]
    
    passed = 0
    failed = 0
    
    for test in tests:
        try:
            if test():
                passed += 1
            else:
                failed += 1
        except Exception as e:
            print(f"  ✗ ОШИБКА: {e}")
            failed += 1
    
    print("\n" + "=" * 60)
    print(f"РЕЗУЛЬТАТЫ: {passed} пройдено, {failed} провалено")
    print("=" * 60)
    
    return failed == 0


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
