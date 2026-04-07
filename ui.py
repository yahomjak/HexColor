"""
ui.py - Интерфейс пользователя и анимации HexColorLogic

Содержит:
- Класс Animation: менеджер анимаций
- Класс UI: палитра, HUD (счёт, раунд), кнопка рестарта
- Масштабирование при изменении размера окна
- Отрисовка UI элементов
"""

import pygame
from constants import (
    WINDOW_WIDTH,
    WINDOW_HEIGHT,
    UI_BACKGROUND,
    UI_PANEL_BG,
    UI_TEXT_COLOR,
    UI_ACCENT,
    UI_HIGHLIGHT,
    UI_BORDER,
    UI_HELP_BG,
    UI_OVERLAY_BG,
    UI_PANEL_HEIGHT,
    UI_PANEL_PADDING,
    PALETTE_COLORS,
    PALETTE_SLOT_SIZE,
    PALETTE_SPACING,
    CHIP_COLORS,
    ANIMATION_DURATION,
    ANIMATION_SPAWN_SCALE,
    ANIMATION_DESPAWN_SCALE,
)


class Animation:
    """
    Класс для управления одной анимацией.
    """

    def __init__(self, anim_type: str, duration: int = ANIMATION_DURATION):
        """
        Инициализация анимации.
        
        :param anim_type: 'spawn', 'despawn', 'mix'
        :param duration: длительность в мс
        """
        self.anim_type = anim_type
        self.duration = duration
        self.start_time = pygame.time.get_ticks()
        self.finished = False
    
    def get_progress(self) -> float:
        """
        Возвращает прогресс анимации от 0.0 до 1.0.
        """
        elapsed = pygame.time.get_ticks() - self.start_time
        progress = min(elapsed / self.duration, 1.0)
        
        if progress >= 1.0:
            self.finished = True
        
        # Easing функция (ease-in-out)
        return self._ease_in_out(progress)
    
    def get_scale(self) -> float:
        """
        Возвращает текущий масштаб для анимации.
        """
        if self.anim_type == 'despawn':
            progress = self.get_progress()
            return 1.0 - progress
        elif self.anim_type in ('spawn', 'mix'):
            progress = self.get_progress()
            if self.anim_type == 'mix':
                # Для смешения - пульсация
                import math
                return 1.0 + 0.2 * math.sin(progress * 3.14159)
            return progress
        return 1.0
    
    def get_alpha(self) -> int:
        """
        Возвращает текущую прозрачность (0-255).
        """
        if self.anim_type == 'despawn':
            progress = self.get_progress()
            return int(255 * (1.0 - progress))
        elif self.anim_type == 'spawn':
            progress = self.get_progress()
            return int(255 * progress)
        return 255
    
    def _ease_in_out(self, t: float) -> float:
        """Easing функция для плавности."""
        if t < 0.5:
            return 2 * t * t
        else:
            return -1 + (4 - 2 * t) * t
    
    def is_finished(self) -> bool:
        """Проверяет, завершена ли анимация."""
        return self.finished


class UI:
    """
    Управление интерфейсом пользователя.
    """

    def __init__(self, screen: pygame.Surface):
        """
        Инициализация UI.
        
        :param screen: поверхность pygame
        """
        self.screen = screen
        self.scale_x = 1.0
        self.scale_y = 1.0
        
        # Шрифты
        self.font_large = None
        self.font_medium = None
        self.font_small = None
        self._init_fonts()
        
        # Кнопка рестарта
        self.restart_button_rect = pygame.Rect(0, 0, 0, 0)
        self._calculate_restart_button()

        # Кнопка помощи
        self.help_button_rect = pygame.Rect(0, 0, 0, 0)
        self._calculate_help_button()
        
        # Слоты палитры
        self.palette_rects = []
        self._calculate_palette_slots()
    
    def _init_fonts(self):
        """Инициализация шрифтов."""
        try:
            self.font_large = pygame.font.SysFont('arial', 36)
            self.font_medium = pygame.font.SysFont('arial', 24)
            self.font_small = pygame.font.SysFont('arial', 18)
        except:
            self.font_large = pygame.font.Font(None, 36)
            self.font_medium = pygame.font.Font(None, 24)
            self.font_small = pygame.font.Font(None, 18)
    
    def _calculate_restart_button(self):
        """Расчёт позиции кнопки рестарта."""
        width = 120 * self.scale_x
        height = 40 * self.scale_y
        x = WINDOW_WIDTH * self.scale_x - UI_PANEL_PADDING * self.scale_x - width
        y = (UI_PANEL_HEIGHT - height) / 2
        self.restart_button_rect = pygame.Rect(x, y, width, height)

    def _calculate_help_button(self):
        """Расчёт позиции кнопки помощи (слева от рестарта)."""
        width = 40 * self.scale_x
        height = 40 * self.scale_y
        restart_x = self.restart_button_rect.left
        x = restart_x - UI_PANEL_PADDING * self.scale_x - width
        y = (UI_PANEL_HEIGHT - height) / 2
        self.help_button_rect = pygame.Rect(x, y, width, height)
    
    def _calculate_palette_slots(self):
        """Расчёт позиций слотов палитры."""
        self.palette_rects = []
        total_width = len(PALETTE_COLORS) * (PALETTE_SLOT_SIZE + PALETTE_SPACING)
        start_x = (WINDOW_WIDTH - total_width) / 2
        
        for i, color in enumerate(PALETTE_COLORS):
            x = start_x + i * (PALETTE_SLOT_SIZE + PALETTE_SPACING)
            y = (UI_PANEL_HEIGHT - PALETTE_SLOT_SIZE) / 2 + 40
            rect = pygame.Rect(
                x * self.scale_x,
                y * self.scale_y,
                PALETTE_SLOT_SIZE * self.scale_x,
                PALETTE_SLOT_SIZE * self.scale_y
            )
            self.palette_rects.append((color, rect))
    
    def update_scale(self, width: int, height: int):
        """
        Обновление коэффициента масштабирования.
        
        :param width: новая ширина
        :param height: новая высота
        """
        self.scale_x = width / WINDOW_WIDTH
        self.scale_y = height / WINDOW_HEIGHT
        
        # Пересчитываем позиции
        self._calculate_restart_button()
        self._calculate_help_button()
        self._calculate_palette_slots()
        
        # Обновляем шрифты
        font_size_large = int(36 * min(self.scale_x, self.scale_y))
        font_size_medium = int(24 * min(self.scale_x, self.scale_y))
        font_size_small = int(18 * min(self.scale_x, self.scale_y))
        
        try:
            self.font_large = pygame.font.SysFont('arial', font_size_large)
            self.font_medium = pygame.font.SysFont('arial', font_size_medium)
            self.font_small = pygame.font.SysFont('arial', font_size_small)
        except:
            self.font_large = pygame.font.Font(None, font_size_large)
            self.font_medium = pygame.font.Font(None, font_size_medium)
            self.font_small = pygame.font.Font(None, font_size_small)
    
    def draw_background(self):
        """Отрисовка фона."""
        self.screen.fill(UI_BACKGROUND)
    
    def draw_panel(self):
        """Отрисовка верхней панели."""
        panel_rect = pygame.Rect(0, 0, 
                                WINDOW_WIDTH * self.scale_x, 
                                UI_PANEL_HEIGHT * self.scale_y)
        pygame.draw.rect(self.screen, UI_PANEL_BG, panel_rect)
        pygame.draw.line(self.screen, UI_BORDER,
                        (0, UI_PANEL_HEIGHT * self.scale_y),
                        (WINDOW_WIDTH * self.scale_x, UI_PANEL_HEIGHT * self.scale_y),
                        2)
    
    def draw_hud(self, score: int, round_num: int, game_over: bool = False):
        """
        Отрисовка HUD (счёт, раунд).
        
        :param score: текущий счёт
        :param round_num: номер раунда
        :param game_over: флаг конца игры
        """
        # Счёт
        score_text = self.font_medium.render(f"Счёт: {score}", True, UI_TEXT_COLOR)
        score_rect = score_text.get_rect(topleft=(UI_PANEL_PADDING * self.scale_x, 
                                                   10 * self.scale_y))
        self.screen.blit(score_text, score_rect)
        
        # Раунд
        round_text = self.font_medium.render(f"Раунд: {round_num}", True, UI_TEXT_COLOR)
        round_rect = round_text.get_rect(topleft=(UI_PANEL_PADDING * self.scale_x,
                                                   45 * self.scale_y))
        self.screen.blit(round_text, round_rect)
        
        # Конец игры
        if game_over:
            game_over_text = self.font_large.render("ИГРА ОКОНЧЕНА", True, UI_ACCENT)
            game_over_rect = game_over_text.get_rect(center=(WINDOW_WIDTH * self.scale_x / 2,
                                                             30 * self.scale_y))
            self.screen.blit(game_over_text, game_over_rect)
            
            final_text = self.font_medium.render(f"Итоговый счёт: {score}", True, UI_ACCENT)
            final_rect = final_text.get_rect(center=(WINDOW_WIDTH * self.scale_x / 2,
                                                     70 * self.scale_y))
            self.screen.blit(final_text, final_rect)
    
    def draw_palette(self, selected_colors: list):
        """
        Отрисовка палитры цветов.
        
        :param selected_colors: список выбранных цветов
        """
        for color, rect in self.palette_rects:
            # Фон слота
            pygame.draw.rect(self.screen, UI_BORDER, rect, border_radius=8)
            
            # Цветной круг
            color_value = CHIP_COLORS[color]
            center = rect.center
            radius = min(rect.width, rect.height) * 0.4
            
            pygame.draw.circle(self.screen, color_value, center, radius)
            
            # Если выбран - обводка
            if color in selected_colors:
                pygame.draw.circle(self.screen, UI_HIGHLIGHT, center, radius + 3, 4)
    
    def draw_restart_button(self):
        """Отрисовка кнопки рестарта."""
        pygame.draw.rect(self.screen, UI_ACCENT, self.restart_button_rect,
                        border_radius=8)

        text = self.font_medium.render("Рестарт", True, (255, 255, 255))
        text_rect = text.get_rect(center=self.restart_button_rect.center)
        self.screen.blit(text, text_rect)

    def draw_help_button(self):
        """Отрисовка кнопки помощи."""
        pygame.draw.rect(self.screen, UI_HELP_BG, self.help_button_rect,
                        border_radius=8)

        text = self.font_large.render("?", True, (255, 255, 255))
        text_rect = text.get_rect(center=self.help_button_rect.center)
        self.screen.blit(text, text_rect)

    def is_help_clicked(self, pos: tuple) -> bool:
        """Проверяет, кликнута ли кнопка помощи."""
        return self.help_button_rect.collidepoint(pos)
    
    def draw_placement_hint(self, selected_colors: list, selected_cells_count: int):
        """
        Отрисовка подсказки о размещении.
        
        :param selected_colors: выбранные цвета
        :param selected_cells_count: количество размещённых фишек
        """
        if not selected_colors:
            return
        
        remaining = len(selected_colors) - selected_cells_count
        if remaining > 0:
            hint_text = self.font_small.render(
                f"Выберите {remaining} ячейк{'у' if remaining == 1 else 'и'} на поле",
                True, UI_TEXT_COLOR
            )
            hint_rect = hint_text.get_rect(
                center=(WINDOW_WIDTH * self.scale_x / 2,
                       (UI_PANEL_HEIGHT - 15) * self.scale_y)
            )
            self.screen.blit(hint_text, hint_rect)
    
    def is_restart_clicked(self, pos: tuple) -> bool:
        """
        Проверяет, кликнута ли кнопка рестарта.
        
        :param pos: (x, y) позиция клика
        :return: True если кнопка рестарта
        """
        return self.restart_button_rect.collidepoint(pos)
    
    def get_palette_color_at(self, pos: tuple) -> str | None:
        """
        Возвращает цвет палитры под курсором.
        
        :param pos: (x, y) позиция клика
        :return: название цвета или None
        """
        for color, rect in self.palette_rects:
            if rect.collidepoint(pos):
                return color
        return None
    
    def draw_all(self, score: int, round_num: int, selected_colors: list,
                 selected_cells_count: int, game_over: bool = False):
        """
        Отрисовка всего UI.
        
        :param score: счёт
        :param round_num: раунд
        :param selected_colors: выбранные цвета
        :param selected_cells_count: количество размещённых фишек
        :param game_over: флаг конца игры
        """
        self.draw_background()
        self.draw_panel()
        self.draw_hud(score, round_num, game_over)
        self.draw_palette(selected_colors)
        self.draw_help_button()
        self.draw_restart_button()
        self.draw_placement_hint(selected_colors, selected_cells_count)

    def draw_help_overlay(self):
        """Отрисовка модального окна справки с правилами."""
        # Затемнённый фон
        overlay = pygame.Surface(
            (self.screen.get_width(), self.screen.get_height()),
            pygame.SRCALPHA
        )
        overlay.fill(UI_OVERLAY_BG)
        self.screen.blit(overlay, (0, 0))

        # Панель справки
        panel_w = min(600 * self.scale_x, self.screen.get_width() * 0.85)
        panel_h = min(520 * self.scale_y, self.screen.get_height() * 0.85)
        panel_x = (self.screen.get_width() - panel_w) / 2
        panel_y = (self.screen.get_height() - panel_h) / 2

        panel_rect = pygame.Rect(panel_x, panel_y, panel_w, panel_h)
        pygame.draw.rect(self.screen, UI_PANEL_BG, panel_rect, border_radius=12)
        pygame.draw.rect(self.screen, UI_ACCENT, panel_rect, 3, border_radius=12)

        # Заголовок
        title = self.font_large.render("Правила игры", True, UI_TEXT_COLOR)
        title_rect = title.get_rect(centerx=panel_rect.centerx, top=panel_y + 15 * self.scale_y)
        self.screen.blit(title, title_rect)

        # Правила
        rules = [
            "• В начале раунда на поле появляется 1 цветная фишка.",
            "• Каждые 3 раунда появляется чёрная фишка (блокировка).",
            "• Выберите 2 цвета из палитры на панели сверху.",
            "• Кликните на 2 свободные ячейки на поле.",
            "• Цепочка из 4+ фишек одного цвета очищается.",
            "• Базовые цвета: 1 очко за фишку.",
            "• Смешанные цвета: 2 очка за фишку.",
            "• Если очистки нет — соседние базовые цвета",
            "  смешиваются: R+Y=O, R+B=P, Y+B=G.",
            "• Игра заканчивается, когда свободных ячеек < 2.",
        ]

        text_y = title_rect.bottom + 15 * self.scale_y
        for line in rules:
            text = self.font_small.render(line, True, UI_TEXT_COLOR)
            self.screen.blit(text, (panel_x + 20 * self.scale_x, text_y))
            text_y += 22 * self.scale_y

        # Кнопка закрытия
        close_w = 100 * self.scale_x
        close_h = 36 * self.scale_y
        close_x = panel_rect.centerx - close_w / 2
        close_y = panel_rect.bottom - close_h - 15 * self.scale_y
        close_rect = pygame.Rect(close_x, close_y, close_w, close_h)
        pygame.draw.rect(self.screen, UI_ACCENT, close_rect, border_radius=8)
        close_text = self.font_medium.render("Понятно", True, (255, 255, 255))
        close_text_rect = close_text.get_rect(center=close_rect.center)
        self.screen.blit(close_text, close_text_rect)

        # Сохраняем rect кнопки закрытия для обработки клика
        self._help_close_rect = close_rect

    def is_help_close_clicked(self, pos: tuple) -> bool:
        """Проверяет, кликнута ли кнопка закрытия справки."""
        if hasattr(self, '_help_close_rect'):
            return self._help_close_rect.collidepoint(pos)
        return False
