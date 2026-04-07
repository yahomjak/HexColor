"""
main.py - Основной игровой модуль HexColorLogic

Содержит:
- Инициализация pygame
- Игровой цикл
- Обработка событий
- Управление состоянием игры
- Интеграция всех модулей
"""

import pygame
import sys
from hexgrid import HexGrid
from game_logic import GameLogic
from ui import UI, Animation
from constants import (
    WINDOW_WIDTH,
    WINDOW_HEIGHT,
    WINDOW_FLAGS,
    FPS,
    UI_PANEL_HEIGHT,
    HEX_RADIUS,
)


class Game:
    """
    Основной класс игры.
    """

    def __init__(self):
        """Инициализация игры."""
        # Инициализация pygame
        pygame.init()
        
        # Создание окна
        self.screen = pygame.display.set_mode(
            (WINDOW_WIDTH, WINDOW_HEIGHT), WINDOW_FLAGS
        )
        pygame.display.set_caption("HexColorLogic")
        
        # Часы для FPS
        self.clock = pygame.time.Clock()
        
        # Создание сетки
        self.grid = HexGrid(side_length=6, hex_radius=HEX_RADIUS)
        
        # Игровая логика
        self.game_logic = GameLogic(self.grid)
        
        # UI
        self.ui = UI(self.screen)

        # Состояние окна справки
        self.help_visible = False
        
        # Словарь активных анимаций: {(q, r): Animation}
        self.animations = {}
        
        # Флаг необходимости пересчёта смещения сетки
        self.grid_offset = (0, 0)
        self._update_grid_offset()
        
        # Запуск первого раунда
        self._start_new_round()
    
    def _update_grid_offset(self):
        """Обновление смещения гексагональной сетки."""
        width, height = self.screen.get_size()
        scale = self._update_hex_scale()
        self.grid_offset = self.grid.get_grid_offset(width, height, scale)
        return self.grid_offset
    
    def _update_hex_scale(self) -> float:
        """
        Расчёт коэффициента масштабирования гексагонов.

        :return: коэффициент масштаба
        """
        width, height = self.screen.get_size()

        # Доступная область под UI панелью
        available_width = width - 40  # небольшие отступы по бокам
        available_height = height - UI_PANEL_HEIGHT - 20  # отступ снизу

        # Реальный размер сетки при scale=1
        grid_width_at_1 = self.grid.get_grid_width_at_scale(1.0)
        grid_height_at_1 = self.grid.get_grid_height_at_scale(1.0)

        # Рассчитываем масштаб, чтобы сетка вписалась в доступную область
        scale_x = available_width / grid_width_at_1
        scale_y = available_height / grid_height_at_1

        scale = min(scale_x, scale_y)

        # Ограничиваем масштаб разумными пределами
        return max(min(scale, 1.5), 0.3)
    
    def _start_new_round(self):
        """Запуск нового раунда."""
        anims = self.game_logic.start_round()
        
        # Добавляем анимации
        for (q, r), (anim_type, color) in anims.items():
            self.animations[(q, r)] = Animation(anim_type)
    
    def handle_events(self):
        """Обработка событий pygame."""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            
            elif event.type == pygame.VIDEORESIZE:
                # Обработка изменения размера окна
                self.screen = pygame.display.set_mode(
                    (event.w, event.h), pygame.RESIZABLE
                )
                self.ui.update_scale(event.w, event.h)
                self._update_grid_offset()
                self._update_hex_scale()
            
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                # Левая кнопка мыши
                self._handle_left_click(event.pos)
        
        return True
    
    def _handle_left_click(self, pos: tuple):
        """
        Обработка клика ЛКМ.

        :param pos: (x, y) позиция клика
        """
        # Если открыта справка — проверяем закрытие
        if self.help_visible:
            if self.ui.is_help_close_clicked(pos):
                self.help_visible = False
            return

        # Проверяем кнопку рестарта
        if self.ui.is_restart_clicked(pos):
            self._restart_game()
            return

        # Проверяем кнопку помощи
        if self.ui.is_help_clicked(pos):
            self.help_visible = True
            return
        
        # Проверяем палитру
        palette_color = self.ui.get_palette_color_at(pos)
        if palette_color:
            # Если игра окончена, игнорируем
            if self.game_logic.game_over:
                return
            
            # Если ожидается обработка хода, игнорируем
            if self.game_logic.pending_processing:
                return
            
            # Добавляем цвет в выбор
            self.game_logic.select_palette_color(palette_color)
            return
        
        # Проверяем клик по игровому полю
        if self.game_logic.game_over:
            return
        
        if self.game_logic.pending_processing:
            return
        
        # Если выбраны цвета, пытаемся разместить фишку
        if self.game_logic.selected_colors:
            scale = self._update_hex_scale()
            width, height = self.screen.get_size()
            offset_x, offset_y = self.grid.get_grid_offset(width, height, scale)

            # Определяем ячейку под курсором
            cell = self.grid.get_cell_at_pixel(
                pos[0], pos[1], offset_x, offset_y, scale
            )
            
            if cell:
                q, r = cell
                success = self.game_logic.select_cell(q, r)
                
                if success:
                    # Добавляем анимацию появления
                    color = self.grid.get_cell_color(q, r)
                    self.animations[(q, r)] = Animation('spawn')
    
    def _restart_game(self):
        """Перезапуск игры."""
        self.game_logic.reset()
        self.animations = {}
        self._start_new_round()
    
    def update(self):
        """Обновление состояния игры."""
        # Обрабатываем ход, если нужен
        if self.game_logic.pending_processing:
            result = self.game_logic.process_turn()
            
            # Применяем анимации
            for cell, anim_data in result.get('animations', {}).items():
                if anim_data[0] == 'despawn':
                    self.animations[cell] = Animation('despawn')
                elif anim_data[0] == 'mix':
                    self.animations[cell] = Animation('mix')
            
            # Запускаем следующий раунд с небольшой задержкой
            if not self.game_logic.game_over:
                self._start_new_round()
        
        # Обновляем анимации и удаляем завершённые
        finished_anims = []
        for cell, anim in self.animations.items():
            if anim.is_finished():
                finished_anims.append(cell)
        
        for cell in finished_anims:
            # Если это despawn, очищаем ячейку
            if self.animations[cell].anim_type == 'despawn':
                q, r = cell
                self.grid.set_cell_color(q, r, None)
            del self.animations[cell]
    
    def render(self):
        """Отрисовка кадра."""
        # UI
        self.ui.draw_all(
            self.game_logic.score,
            self.game_logic.round,
            self.game_logic.selected_colors,
            len(self.game_logic.selected_cells),
            self.game_logic.game_over
        )

        # Гексагональная сетка
        scale = self._update_hex_scale()
        width, height = self.screen.get_size()
        offset_x, offset_y = self.grid.get_grid_offset(width, height, scale)

        # Создаём поверхность для сетки с прозрачностью
        grid_surface = pygame.Surface(
            (self.screen.get_width(), self.screen.get_height()),
            pygame.SRCALPHA
        )

        self.grid.draw(grid_surface, offset_x, offset_y, scale, self.animations)
        self.screen.blit(grid_surface, (0, 0))

        # Окно справки (поверх всего)
        if self.help_visible:
            self.ui.draw_help_overlay()
    
    def run(self):
        """
        Запуск игрового цикла.
        """
        running = True
        
        while running:
            # Обработка событий
            running = self.handle_events()
            
            # Обновление
            self.update()
            
            # Отрисовка
            self.render()
            
            # Обновление экрана
            pygame.display.flip()
            
            # Поддержание FPS
            self.clock.tick(FPS)
        
        # Завершение
        pygame.quit()
        sys.exit()


def main():
    """Точка входа."""
    game = Game()
    game.run()


if __name__ == "__main__":
    main()
