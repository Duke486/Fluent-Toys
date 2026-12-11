"""Parameterized Fluent sliding-puzzle interface supporting any N x N difficulty."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QKeyEvent, QPixmap
from PySide6.QtWidgets import (
    QFileDialog,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)
from qfluentwidgets import (
    BodyLabel,
    CardWidget,
    ComboBox,
    InfoBar,
    InfoBarPosition,
    MessageBox,
    MessageBoxBase,
    PrimaryPushButton,
    PushButton,
    StrongBodyLabel,
    SubtitleLabel,
    isDarkTheme,
)
from qfluentwidgets import FluentIcon as FIF

from ...common.config import cfg
from ...common.paths import PUZZLE_IMAGES_DIR
from .engine import SlidingPuzzle

BUILTIN_LEVELS: tuple[tuple[str, str], ...] = (
    ("晨间伸懒腰", "morning_stretch.jpg"),
    ("舞台安可", "stage_encore.jpg"),
    ("夏日向日葵", "summer_sunflower.png"),
    ("绯红微风", "crimson_breeze.png"),
)

BOARD_PIXEL_SIZE = 480


class TileLabel(QLabel):
    """Clickable puzzle tile widget."""

    clicked = Signal(int)

    def __init__(self, index: int, size: int, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.index = index
        self.is_empty = False
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setFixedSize(size, size)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.apply_theme_style()

    def apply_theme_style(self) -> None:
        if isDarkTheme():
            bg = "rgba(255, 255, 255, 0.05)"
            border = "rgba(255, 255, 255, 0.14)"
        else:
            bg = "rgba(255, 255, 255, 0.78)"
            border = "rgba(0, 0, 0, 0.12)"
        self.setStyleSheet(
            f"TileLabel {{ background-color: {bg}; border: 1px solid {border};"
            " border-radius: 4px; }"
            "TileLabel:hover { border: 2px solid #0078D4; }"
        )

    def set_empty_state(self, empty: bool) -> None:
        self.is_empty = empty
        self.setCursor(
            Qt.CursorShape.ArrowCursor if empty else Qt.CursorShape.PointingHandCursor
        )

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton and not self.is_empty:
            self.clicked.emit(self.index)
        super().mousePressEvent(event)


class ImagePreviewDialog(MessageBoxBase):
    """Modal dialog showing the full target image."""

    def __init__(self, image: QPixmap, title: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.title_label = SubtitleLabel(f"原图预览 · {title}", self)
        self.image_label = QLabel(self)
        self.image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.image_label.setPixmap(
            image.scaled(
                420,
                420,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
        )

        self.viewLayout.addWidget(self.title_label)
        self.viewLayout.addWidget(self.image_label)
        self.cancelButton.hide()
        self.yesButton.setText("关闭")
        self.widget.setMinimumWidth(460)


class PuzzlePage(QWidget):
    """Single reusable sliding-puzzle page for 3x3, 4x4, or 5x5 difficulties."""

    def __init__(
        self,
        grid_size: int,
        difficulty_name: str,
        object_name: str,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent=parent)
        self.setObjectName(object_name)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

        self.grid_size = grid_size
        self.difficulty_name = difficulty_name
        self.engine = SlidingPuzzle(grid_size)

        self.tile_size = (BOARD_PIXEL_SIZE - (grid_size - 1) * 4) // grid_size
        self.tiles: list[TileLabel] = []
        self.piece_pixmaps: list[QPixmap] = []
        self.current_image: QPixmap | None = None
        self.current_level_title: str = "未选择"
        self.is_playing: bool = False
        self.elapsed_seconds: int = 0
        self._timer_paused_by_hide: bool = False

        self.timer = QTimer(self)
        self.timer.setInterval(1000)
        self.timer.timeout.connect(self._on_tick)

        self._init_ui()
        cfg.themeChanged.connect(self._refresh_tile_styles)

        # Auto-load the first built-in image so the board is immediately playable.
        self._load_builtin_level(0)

    def _init_ui(self) -> None:
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(20)

        # Left: puzzle board
        board_card = CardWidget(self)
        board_layout = QGridLayout(board_card)
        board_layout.setContentsMargins(10, 10, 10, 10)
        board_layout.setSpacing(4)

        for idx in range(self.engine.total_tiles):
            tile = TileLabel(idx, self.tile_size, board_card)
            tile.clicked.connect(self._on_tile_clicked)
            self.tiles.append(tile)
            row, col = divmod(idx, self.grid_size)
            board_layout.addWidget(tile, row, col)

        main_layout.addWidget(board_card, 0, Qt.AlignmentFlag.AlignCenter)

        # Right: control panel
        control_card = CardWidget(self)
        control_card.setFixedWidth(220)
        ctrl = QVBoxLayout(control_card)
        ctrl.setContentsMargins(16, 18, 16, 18)
        ctrl.setSpacing(12)

        title_text = f"{self.difficulty_name} ({self.grid_size}×{self.grid_size})"
        self.header_label = SubtitleLabel(title_text, control_card)
        ctrl.addWidget(self.header_label)

        self.level_label = BodyLabel("关卡：未选择", control_card)
        ctrl.addWidget(self.level_label)

        self.level_combo = ComboBox(control_card)
        self.level_combo.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        for name, _ in BUILTIN_LEVELS:
            self.level_combo.addItem(name)
        self.level_combo.addItem("自定义图片…")
        self.level_combo.currentIndexChanged.connect(self._on_level_changed)
        ctrl.addWidget(self.level_combo)

        self.custom_file_btn = PushButton(FIF.FOLDER, "选择本地图片", control_card)
        self.custom_file_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.custom_file_btn.clicked.connect(self._choose_custom_image)
        self.custom_file_btn.hide()
        ctrl.addWidget(self.custom_file_btn)

        self.shuffle_btn = PrimaryPushButton(FIF.SYNC, "开始 / 打乱", control_card)
        self.shuffle_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.shuffle_btn.clicked.connect(self.shuffle_puzzle)
        ctrl.addWidget(self.shuffle_btn)

        self.undo_btn = PushButton(FIF.RETURN, "撤销一步", control_card)
        self.undo_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.undo_btn.setEnabled(False)
        self.undo_btn.clicked.connect(self._undo_move)
        ctrl.addWidget(self.undo_btn)

        self.preview_btn = PushButton(FIF.PHOTO, "查看原图", control_card)
        self.preview_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.preview_btn.clicked.connect(self._show_preview)
        ctrl.addWidget(self.preview_btn)

        self.solve_btn = PushButton(FIF.COMPLETED, "一键通关", control_card)
        self.solve_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.solve_btn.clicked.connect(self._auto_solve)
        ctrl.addWidget(self.solve_btn)

        ctrl.addStretch(1)

        self.status_label = BodyLabel("状态：等待开始", control_card)
        self.timer_label = StrongBodyLabel("用时：00:00", control_card)
        self.moves_label = StrongBodyLabel("步数：0", control_card)
        self.hint_label = BodyLabel("提示：支持鼠标点击或方向键 / WASD 移动", control_card)
        self.hint_label.setWordWrap(True)

        ctrl.addWidget(self.status_label)
        ctrl.addWidget(self.timer_label)
        ctrl.addWidget(self.moves_label)
        ctrl.addWidget(self.hint_label)

        main_layout.addWidget(control_card)

    def _refresh_tile_styles(self, _theme=None) -> None:
        for tile in self.tiles:
            tile.apply_theme_style()

    def _on_level_changed(self, index: int) -> None:
        if index == len(BUILTIN_LEVELS):
            self.custom_file_btn.show()
            self._choose_custom_image()
        else:
            self.custom_file_btn.hide()
            self._load_builtin_level(index)
        self.setFocus()

    def _load_builtin_level(self, index: int) -> None:
        if not (0 <= index < len(BUILTIN_LEVELS)):
            return
        title, filename = BUILTIN_LEVELS[index]
        self.load_image(PUZZLE_IMAGES_DIR / filename, display_name=title)

    def _choose_custom_image(self) -> None:
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "选择拼图图片",
            "",
            "图片文件 (*.png *.jpg *.jpeg *.bmp *.webp)",
        )
        if file_path:
            path = Path(file_path)
            self.load_image(path, display_name=path.stem)

    def load_image(self, image_path: Path, *, display_name: str | None = None) -> bool:
        """Load, center-crop to square, and slice an image into puzzle tiles."""
        pixmap = QPixmap(str(image_path))
        if pixmap.isNull():
            InfoBar.error(
                title="图片加载失败",
                content=f"无法读取图片：{image_path.name}",
                position=InfoBarPosition.TOP_RIGHT,
                duration=2500,
                parent=self,
            )
            return False

        side = min(pixmap.width(), pixmap.height())
        cropped = pixmap.copy(
            (pixmap.width() - side) // 2,
            (pixmap.height() - side) // 2,
            side,
            side,
        )
        self.current_image = cropped
        self.piece_pixmaps = self._slice_image(cropped)
        self.current_level_title = display_name or image_path.stem
        short_name = (
            self.current_level_title
            if len(self.current_level_title) <= 10
            else f"{self.current_level_title[:9]}…"
        )
        self.level_label.setText(f"关卡：{short_name}")

        self._reset_timer()
        self.engine.reset()
        self.is_playing = False
        self.status_label.setText("状态：等待开始")
        self._render_board(show_full_completed=True)
        return True

    def _slice_image(self, square_image: QPixmap) -> list[QPixmap]:
        piece_side = square_image.width() // self.grid_size
        pieces: list[QPixmap] = []
        for idx in range(self.engine.total_tiles):
            row, col = divmod(idx, self.grid_size)
            tile_px = square_image.copy(col * piece_side, row * piece_side, piece_side, piece_side)
            scaled = tile_px.scaled(
                self.tile_size - 2,
                self.tile_size - 2,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            pieces.append(scaled)
        return pieces

    def _render_board(self, *, show_full_completed: bool = False) -> None:
        if not self.piece_pixmaps:
            return
        for cell_idx, tile in enumerate(self.tiles):
            piece_id = self.engine.board[cell_idx]
            if piece_id == self.engine.empty_tile and not show_full_completed:
                tile.clear()
                tile.set_empty_state(True)
            else:
                tile.setPixmap(self.piece_pixmaps[piece_id])
                tile.set_empty_state(False)
        self.moves_label.setText(f"步数：{self.engine.moves}")
        self.undo_btn.setEnabled(self.is_playing and self.engine.can_undo)

    def shuffle_puzzle(self) -> None:
        if not self.piece_pixmaps:
            return
        self._reset_timer()
        self.engine.shuffle()
        self.is_playing = True
        self.status_label.setText("状态：挑战中")
        self._render_board(show_full_completed=False)
        self.setFocus()

    def _on_tile_clicked(self, index: int) -> None:
        if not self.piece_pixmaps:
            return
        if not self.is_playing:
            InfoBar.info(
                title="尚未开局",
                content="请先点击右侧「开始 / 打乱」按钮开始拼图。",
                position=InfoBarPosition.TOP_RIGHT,
                duration=2000,
                parent=self,
            )
            return
        if self.engine.move_tile(index):
            self._ensure_timer_started()
            self._after_move()

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if not self.is_playing or not self.piece_pixmaps:
            super().keyPressEvent(event)
            return

        key_map = {
            Qt.Key.Key_Up: "up",
            Qt.Key.Key_W: "up",
            Qt.Key.Key_Down: "down",
            Qt.Key.Key_S: "down",
            Qt.Key.Key_Left: "left",
            Qt.Key.Key_A: "left",
            Qt.Key.Key_Right: "right",
            Qt.Key.Key_D: "right",
        }
        direction = key_map.get(event.key())
        if direction and self.engine.move_direction(direction):
            self._ensure_timer_started()
            self._after_move()
            event.accept()
            return
        super().keyPressEvent(event)

    def _undo_move(self) -> None:
        if not self.is_playing:
            return
        if self.engine.undo():
            self._render_board(show_full_completed=False)
        self.setFocus()

    def _after_move(self) -> None:
        if self.engine.is_solved():
            self.is_playing = False
            self.timer.stop()
            self.status_label.setText("状态：已通关")
            self._render_board(show_full_completed=True)
            MessageBox(
                "恭喜通关！",
                f"你完成了 {self.current_level_title}（{self.grid_size}×{self.grid_size}）\n"
                f"用时：{self._format_time()} · 步数：{self.engine.moves}",
                self,
            ).exec()
        else:
            self._render_board(show_full_completed=False)

    def _auto_solve(self) -> None:
        if not self.piece_pixmaps:
            return
        self.timer.stop()
        self.is_playing = False
        self.engine.reset()
        self.status_label.setText("状态：已还原")
        self._render_board(show_full_completed=True)
        InfoBar.info(
            title="已一键还原",
            content=f"当前关卡已还原为完整拼图（用时 {self._format_time()}）。",
            position=InfoBarPosition.TOP_RIGHT,
            duration=2200,
            parent=self,
        )

    def _show_preview(self) -> None:
        if self.current_image is None:
            return
        ImagePreviewDialog(self.current_image, self.current_level_title, self).exec()
        self.setFocus()

    def hideEvent(self, event) -> None:
        if self.timer.isActive():
            self.timer.stop()
            self._timer_paused_by_hide = True
        super().hideEvent(event)

    def showEvent(self, event) -> None:
        super().showEvent(event)
        if self._timer_paused_by_hide and self.is_playing:
            self._timer_paused_by_hide = False
            self.timer.start()
        self.setFocus()

    def _ensure_timer_started(self) -> None:
        if not self.timer.isActive():
            self.timer.start()

    def _on_tick(self) -> None:
        self.elapsed_seconds += 1
        self.timer_label.setText(f"用时：{self._format_time()}")

    def _reset_timer(self) -> None:
        self.timer.stop()
        self._timer_paused_by_hide = False
        self.elapsed_seconds = 0
        self.timer_label.setText("用时：00:00")

    def _format_time(self) -> str:
        minutes, seconds = divmod(self.elapsed_seconds, 60)
        return f"{minutes:02d}:{seconds:02d}"
