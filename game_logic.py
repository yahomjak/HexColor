"""
game_logic.py - Игровая логика HexColorLogic

Содержит:
- Класс GameLogic: управление состоянием игры
- Спавн фишек (цветных и чёрных)
- Поиск связных компонент (BFS)
- Очистка цепочек и подсчёт очков
- Смешение цветов
- Проверка условий завершения игры
"""

import random
from collections import deque
from hexgrid import HexGrid
from constants import (
    COLOR_MIXING,
    BASE_COLORS,
    MIXED_COLORS,
    MIN_CHAIN_SIZE,
    POINTS_BASE,
    POINTS_MIXED,
    CHIPS_PER_TURN,
    BLACK_CHIP_INTERVAL,
    PALETTE_COLORS,
)


class GameLogic:
    """
    Управление игровой логикой.
    """

    def __init__(self, grid: HexGrid):
        """
        Инициализация игровой логики.
        
        :param grid: экземпляр HexGrid
        """
        self.grid = grid
        self.score = 0
        self.round = 0
        self.game_over = False
        
        # Выбранные цвета из палитры (максимум 2)
        self.selected_colors = []
        
        # Выбранные ячейки для размещения (максимум 2)
        self.selected_cells = []
        
        # Состояние хода: True если игрок разместил фишки и нужно обработать
        self.pending_processing = False
    
    def start_round(self) -> dict:
        """
        Начало нового раунда: спавн цветной фишки и возможно чёрной.
        
        :return: словарь с анимациями {(q, r): Animation}
        """
        if self.game_over:
            return {}
        
        self.round += 1
        animations = {}
        
        # Авто-спавн цветной фишки
        spawn_result = self._spawn_chip(color_type='random')
        if spawn_result:
            q, r, color = spawn_result
            animations[(q, r)] = ('spawn', color)
        
        # Каждый 3-й раунд - спавн чёрной фишки
        if self.round % BLACK_CHIP_INTERVAL == 0:
            black_spawn = self._spawn_chip(color_type='black')
            if black_spawn:
                q, r, color = black_spawn
                animations[(q, r)] = ('spawn', 'black')
        
        # Проверяем, есть ли место для хода
        if not self.can_make_move():
            self.game_over = True
        
        return animations
    
    def _spawn_chip(self, color_type: str = 'random') -> tuple | None:
        """
        Спавн фишки на случайной свободной ячейке.
        
        :param color_type: 'random' для цветной, 'black' для чёрной
        :return: (q, r, color) или None если нет места
        """
        free_cells = self.grid.get_free_cells()
        if not free_cells:
            return None
        
        q, r = random.choice(free_cells)
        
        if color_type == 'black':
            color = 'black'
        else:
            # Случайный базовый цвет
            color = random.choice(BASE_COLORS)
        
        self.grid.set_cell_color(q, r, color)
        return (q, r, color)
    
    def select_palette_color(self, color: str):
        """
        Выбор цвета из палитры.
        
        :param color: название цвета
        """
        # Если уже выбрано 2 цвета, сбрасываем
        if len(self.selected_colors) >= CHIPS_PER_TURN:
            self.selected_colors = []
            self.selected_cells = []
        
        # Добавляем цвет (если ещё не достигли лимита)
        if len(self.selected_colors) < CHIPS_PER_TURN:
            self.selected_colors.append(color)
    
    def select_cell(self, q: int, r: int) -> bool:
        """
        Выбор ячейки для размещения фишки.
        
        :param q: q координата
        :param r: r координата
        :return: True если ячейка выбрана успешно
        """
        # Проверяем, можно ли сделать выбор
        if len(self.selected_cells) >= len(self.selected_colors):
            return False
        
        # Проверяем, что ячейка свободна
        if self.grid.get_cell_color(q, r) is not None:
            return False
        
        # Проверяем, что ячейка ещё не выбрана
        if (q, r) in self.selected_cells:
            return False
        
        self.selected_cells.append((q, r))
        
        # Размещаем фишку
        color_index = len(self.selected_cells) - 1
        color = self.selected_colors[color_index]
        self.grid.set_cell_color(q, r, color)
        
        # Если разместили все фишки - запускаем обработку
        if len(self.selected_cells) == CHIPS_PER_TURN:
            self.pending_processing = True
        
        return True
    
    def process_turn(self) -> dict:
        """
        Обработка хода после размещения всех фишек.
        Сначала проверяем очистку, потом смешение.
        
        :return: словарь с анимациями и очками
        """
        if not self.pending_processing:
            return {}
        
        self.pending_processing = False
        result = {
            'animations': {},
            'score_gained': 0,
            'cleared_cells': [],
            'mixed_cells': [],
        }
        
        # Условие 1: Поиск и очистка связных компонент
        cleared = self._check_and_clear_chains()
        if cleared:
            result['cleared_cells'] = cleared
            result['animations'] = {cell: ('despawn',) for cell in cleared}
            # Очки уже начислены в _check_and_clear_chains

        # Условие 2: Смешение (только если не было очистки)
        if not cleared:
            mixed = self._check_and_mix_colors()
            if mixed:
                result['mixed_cells'] = list(mixed.keys())
                result['animations'] = {
                    cell: ('mix', new_color) 
                    for cell, new_color in mixed.items()
                }
        
        # Сбрасываем выбор
        self.selected_colors = []
        self.selected_cells = []
        
        # Проверяем конец игры
        if not self.can_make_move():
            self.game_over = True
        
        return result
    
    def _get_connected_components(self) -> list:
        """
        Поиск всех связных компонент одного цвета (BFS).
        
        :return: список компонент, каждая - список [(q, r), ...]
        """
        visited = set()
        components = []
        
        for (q, r), color in self.grid.cells.items():
            # Пропускаем пустые и чёрные ячейки
            if color is None or color == 'black':
                continue
            
            # Если уже посещена, пропускаем
            if (q, r) in visited:
                continue
            
            # BFS для поиска компоненты
            component = []
            queue = deque([(q, r)])
            visited.add((q, r))
            
            while queue:
                cq, cr = queue.popleft()
                component.append((cq, cr))
                
                # Проверяем соседей
                for nq, nr in self.grid.get_neighbors(cq, cr):
                    if (nq, nr) not in visited:
                        neighbor_color = self.grid.get_cell_color(nq, nr)
                        if neighbor_color == color:
                            visited.add((nq, nr))
                            queue.append((nq, nr))
            
            components.append(component)
        
        return components
    
    def _check_and_clear_chains(self) -> list:
        """
        Проверка и очистка связных компонент размером > 4.
        
        :return: список очищенных ячеек [(q, r), ...]
        """
        components = self._get_connected_components()
        cleared = []
        score_gained = 0
        
        for component in components:
            if len(component) >= MIN_CHAIN_SIZE:
                # Начисляем очки за каждую фишку
                for q, r in component:
                    color = self.grid.get_cell_color(q, r)
                    if color in BASE_COLORS:
                        score_gained += POINTS_BASE
                    elif color in MIXED_COLORS:
                        score_gained += POINTS_MIXED
                
                # Очищаем ячейки
                for q, r in component:
                    self.grid.set_cell_color(q, r, None)
                    cleared.append((q, r))
        
        self.score += score_gained
        return cleared
    
    def _check_and_mix_colors(self) -> dict:
        """
        Проверка и смешение соседних базовых цветов.
        Выполняется однократно за раунд.
        
        :return: словарь {(q, r): new_color} для смешанных ячеек
        """
        # Создаём снимок текущего состояния
        cell_snapshot = dict(self.grid.cells)
        
        # Собираем все пары соседних ячеек с базовыми цветами
        processed_cells = set()  # Чтобы не обрабатывать одну ячейку дважды
        mixed = {}
        
        # Перебираем все ячейки в отсортированном порядке для детерминизма
        all_cells = sorted(cell_snapshot.keys())
        
        for q, r in all_cells:
            color = cell_snapshot[(q, r)]
            
            # Пропускаем пустые, чёрные и уже обработанные
            if color is None or color == 'black':
                continue
            if (q, r) in processed_cells:
                continue
            
            # Проверяем только базовые цвета
            if color not in BASE_COLORS:
                continue
            
            # Ищем соседа с другим базовым цветом
            neighbors = self.grid.get_neighbors(q, r)
            for nq, nr in sorted(neighbors):
                neighbor_color = cell_snapshot.get((nq, nr))
                
                # Пропускаем неподходящие
                if neighbor_color is None or neighbor_color == 'black':
                    continue
                if neighbor_color not in BASE_COLORS:
                    continue
                if neighbor_color == color:
                    continue
                if (nq, nr) in processed_cells:
                    continue
                
                # Проверяем, можно ли смешать
                mix_key = frozenset({color, neighbor_color})
                if mix_key in COLOR_MIXING:
                    new_color = COLOR_MIXING[mix_key]
                    
                    # Применяем смешение
                    self.grid.set_cell_color(q, r, new_color)
                    self.grid.set_cell_color(nq, nr, new_color)
                    
                    mixed[(q, r)] = new_color
                    mixed[(nq, nr)] = new_color
                    
                    processed_cells.add((q, r))
                    processed_cells.add((nq, nr))
                    
                    # Обновляем снимок
                    cell_snapshot[(q, r)] = new_color
                    cell_snapshot[(nq, nr)] = new_color
                    
                    break  # Переходим к следующей ячейке
        
        return mixed
    
    def can_make_move(self) -> bool:
        """
        Проверяет, можно ли совершить ход.
        
        :return: True если есть хотя бы 2 свободные ячейки
        """
        free_cells = self.grid.get_free_cells()
        return len(free_cells) >= CHIPS_PER_TURN
    
    def reset(self):
        """Сброс игры к начальному состоянию."""
        self.score = 0
        self.round = 0
        self.game_over = False
        self.selected_colors = []
        self.selected_cells = []
        self.pending_processing = False
        
        # Очищаем сетку
        for coord in self.grid.cells:
            self.grid.cells[coord] = None
