"""
hexgrid.py - Гексагональная сетка для игры HexColorLogic

Содержит:
- Класс HexGrid: управление гексагональной сеткой
- Cube coordinates система
- Отрисовка гексагонов через pygame.draw
- Расчёт соседства и конвертация координат
- Обработка кликов (определение ячейки под курсором)
"""

import math
import pygame
from constants import (
    HEX_SIDE_LENGTH,
    HEX_RADIUS,
    HEX_DIRECTIONS,
    UI_PANEL_HEIGHT,
    COLOR_BLACK,
    CHIP_COLORS,
)


class HexGrid:
    """
    Гексагональная сетка с использованием cube coordinates.
    
    Cube coordinates: (q, r, s) где q + r + s = 0
    Для хранения используем (q, r), так как s = -q - r
    """

    def __init__(self, side_length: int = HEX_SIDE_LENGTH, hex_radius: float = HEX_RADIUS):
        """
        Инициализация гексагональной сетки.
        
        :param side_length: сторона поля в ячейках (n)
        :param hex_radius: радиус одного гексагона
        """
        self.side_length = side_length
        self.hex_radius = hex_radius
        
        # Словарь ячеек: {(q, r): color_or_None}
        # color_or_None: None (пусто), строка цвета, 'black' (заблокировано)
        self.cells = {}
        
        # Инициализация всех ячеек
        self._initialize_grid()
    
    def _initialize_grid(self):
        """Создание всех ячеек гексагонального поля."""
        n = self.side_length
        for q in range(-(n - 1), n):
            for r in range(-(n - 1), n):
                # Проверяем, что ячейка находится в пределах гексагона
                if abs(q + r) <= (n - 1):
                    self.cells[(q, r)] = None
    
    def get_all_cells(self) -> list:
        """Возвращает список всех координат ячеек."""
        return list(self.cells.keys())
    
    def get_free_cells(self) -> list:
        """Возвращает список свободных ячеек (пустых или не заблокированных)."""
        return [coord for coord, color in self.cells.items() if color is None]
    
    def get_occupied_cells(self) -> list:
        """Возвращает список занятых ячеек."""
        return [coord for coord, color in self.cells.items() if color is not None]
    
    def get_cell_color(self, q: int, r: int) -> str | None:
        """Возвращает цвет ячейки или None."""
        return self.cells.get((q, r))
    
    def set_cell_color(self, q: int, r: int, color: str | None):
        """Устанавливает цвет ячейки."""
        if (q, r) in self.cells:
            self.cells[(q, r)] = color
    
    def is_blocked(self, q: int, r: int) -> bool:
        """Проверяет, заблокирована ли ячейка чёрной фишкой."""
        return self.cells.get((q, r)) == 'black'
    
    def get_neighbors(self, q: int, r: int) -> list:
        """
        Возвращает список координат соседних ячеек.
        
        :param q: q координата
        :param r: r координата
        :return: список кортежей (q, r) соседей
        """
        neighbors = []
        for dq, dr, ds in HEX_DIRECTIONS:
            nq, nr = q + dq, r + dr
            if (nq, nr) in self.cells:
                neighbors.append((nq, nr))
        return neighbors
    
    def hex_to_pixel(self, q: int, r: int, scale: float = 1.0) -> tuple:
        """
        Конвертация гексагональных координат в экранные (pointy-top ориентация).
        
        :param q: q координата
        :param r: r координата
        :param scale: коэффициент масштабирования
        :return: (x, y) экранные координаты центра гексагона
        """
        radius = self.hex_radius * scale
        
        # Pointy-top ориентация
        x = radius * (math.sqrt(3) * q + math.sqrt(3) / 2 * r)
        y = radius * (3.0 / 2 * r)
        
        return (x, y)
    
    def pixel_to_hex(self, pixel_x: float, pixel_y: float, scale: float = 1.0) -> tuple:
        """
        Конвертация экранных координат в гексагональные (с округлением).
        
        :param pixel_x: экранная x координата
        :param pixel_y: экранная y координата
        :param scale: коэффициент масштабирования
        :return: (q, r) гексагональные координаты
        """
        radius = self.hex_radius * scale
        
        # Обратное преобразование для pointy-top
        q = (math.sqrt(3) / 3 * pixel_x - 1.0 / 3 * pixel_y) / radius
        r = (2.0 / 3 * pixel_y) / radius
        
        return self._hex_round(q, r)
    
    def _hex_round(self, q: float, r: float) -> tuple:
        """
        Округление дробных гексагональных координат до ближайшего целого гексагона.
        """
        s = -q - r
        
        rq = round(q)
        rr = round(r)
        rs = round(s)
        
        q_diff = abs(rq - q)
        r_diff = abs(rr - r)
        s_diff = abs(rs - s)
        
        if q_diff > r_diff and q_diff > s_diff:
            rq = -rr - rs
        elif r_diff > s_diff:
            rr = -rq - rs
        
        return (int(rq), int(rr))
    
    def get_grid_width_at_scale(self, scale: float = 1.0) -> float:
        """Возвращает ширину сетки при заданном масштабе."""
        min_x, max_x = float('inf'), float('-inf')
        for q, r in self.cells:
            px, _ = self.hex_to_pixel(q, r, scale)
            min_x = min(min_x, px)
            max_x = max(max_x, px)
        return max_x - min_x + 2 * self.hex_radius * scale

    def get_grid_height_at_scale(self, scale: float = 1.0) -> float:
        """Возвращает высоту сетки при заданном масштабе."""
        min_y, max_y = float('inf'), float('-inf')
        for q, r in self.cells:
            _, py = self.hex_to_pixel(q, r, scale)
            min_y = min(min_y, py)
            max_y = max(max_y, py)
        return max_y - min_y + 2 * self.hex_radius * scale

    def get_grid_offset(self, screen_width: int, screen_height: int, scale: float = 1.0) -> tuple:
        """
        Рассчитывает смещение сетки для центрирования на экране.

        :param screen_width: ширина экрана
        :param screen_height: высота экрана
        :param scale: коэффициент масштабирования
        :return: (offset_x, offset_y)
        """
        # Находим границы сетки с учётом масштаба
        min_x, max_x = float('inf'), float('-inf')
        min_y, max_y = float('inf'), float('-inf')

        for q, r in self.cells:
            px, py = self.hex_to_pixel(q, r, scale)
            min_x = min(min_x, px)
            max_x = max(max_x, px)
            min_y = min(min_y, py)
            max_y = max(max_y, py)

        grid_width = max_x - min_x + 2 * self.hex_radius * scale
        grid_height = max_y - min_y + 2 * self.hex_radius * scale

        # Центрируем по горизонтали
        offset_x = (screen_width - grid_width) / 2 - min_x + self.hex_radius * scale

        # Центрируем по вертикали в области под UI панелью
        panel_bottom = UI_PANEL_HEIGHT * scale
        available_height = screen_height - panel_bottom
        offset_y = panel_bottom + (available_height - grid_height) / 2 - min_y + self.hex_radius * scale

        return (offset_x, offset_y)
    
    def get_cell_at_pixel(self, pixel_x: float, pixel_y: float, 
                          offset_x: float, offset_y: float, 
                          scale: float = 1.0) -> tuple | None:
        """
        Определяет, какая ячейка находится под указанными экранными координатами.
        
        :param pixel_x: экранная x координата
        :param pixel_y: экранная y координата
        :param offset_x: смещение сетки по x
        :param offset_y: смещение сетки по y
        :param scale: коэффициент масштабирования
        :return: (q, r) или None
        """
        # Вычитаем смещение
        local_x = pixel_x - offset_x
        local_y = pixel_y - offset_y
        
        # Конвертируем в гексагональные координаты
        q, r = self.pixel_to_hex(local_x, local_y, scale)
        
        # Проверяем, существует ли ячейка
        if (q, r) in self.cells:
            return (q, r)
        return None
    
    def draw(self, screen: pygame.Surface, offset_x: float, offset_y: float, 
             scale: float = 1.0, animations: dict = None):
        """
        Отрисовка всей гексагональной сетки.
        
        :param screen: поверхность pygame для отрисовки
        :param offset_x: смещение сетки по x
        :param offset_y: смещение сетки по y
        :param scale: коэффициент масштабирования
        :param animations: словарь анимаций {(q, r): Animation}
        """
        radius = self.hex_radius * scale

        for (q, r), color in self.cells.items():
            # Экранные координаты центра гексагона
            center_x = self.hex_to_pixel(q, r, scale)[0] + offset_x
            center_y = self.hex_to_pixel(q, r, scale)[1] + offset_y

            # Рассчитываем масштаб анимации
            draw_scale = 1.0
            if animations and (q, r) in animations:
                draw_scale = animations[(q, r)].get_scale()

            # Отрисовка гексагона
            self._draw_hex(screen, center_x, center_y, radius * draw_scale, color)
    
    def _draw_hex(self, screen: pygame.Surface, center_x: float, center_y: float,
                  radius: float, color: str | None):
        """
        Отрисовка одного гексагона.
        
        :param screen: поверхность pygame
        :param center_x: x центра
        :param center_y: y центра
        :param radius: радиус
        :param color: цвет или None
        """
        # Вершины гексагона (pointy-top)
        points = []
        for i in range(6):
            angle_deg = 60 * i - 30
            angle_rad = math.pi / 180 * angle_deg
            x = center_x + radius * math.cos(angle_rad)
            y = center_y + radius * math.sin(angle_rad)
            points.append((x, y))
        
        # Цвет фона ячейки
        if color is None:
            fill_color = (255, 255, 255)
        elif color == 'black':
            fill_color = COLOR_BLACK
        else:
            fill_color = CHIP_COLORS.get(color, (200, 200, 200))
        
        # Отрисовка заполненного гексагона
        pygame.draw.polygon(screen, fill_color, points)
        pygame.draw.polygon(screen, (189, 195, 199), points, 2)
        
        # Если есть цветная фишка, рисуем круг внутри
        if color and color != 'black':
            chip_radius = radius * 0.6
            pygame.draw.circle(screen, fill_color, (center_x, center_y), chip_radius)
        elif color == 'black':
            # Чёрная фишка - крестик
            chip_radius = radius * 0.5
            pygame.draw.circle(screen, (44, 62, 80), (center_x, center_y), chip_radius)
            # Крестик
            cross_size = chip_radius * 0.5
            pygame.draw.line(screen, (255, 255, 255), 
                           (center_x - cross_size, center_y - cross_size),
                           (center_x + cross_size, center_y + cross_size), 3)
            pygame.draw.line(screen, (255, 255, 255),
                           (center_x + cross_size, center_y - cross_size),
                           (center_x - cross_size, center_y + cross_size), 3)
