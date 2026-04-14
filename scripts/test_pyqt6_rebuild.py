#!/usr/bin/env python3
from __future__ import annotations

import math
import sys
from dataclasses import dataclass

try:
    from PyQt6.QtCore import QPointF, QRectF, Qt, QTimer
    from PyQt6.QtGui import QColor, QPainter, QPen
    from PyQt6.QtWidgets import QApplication, QWidget
except ModuleNotFoundError as exc:
    print("PyQt6 is not installed in this environment.")
    print("Install with: pip install PyQt6")
    raise SystemExit(1) from exc


# Extracted from test.html runtime.start(...) payload:
# - startFrame size: 960 x 540 (Contain)
# - 4 circles with centers: (198,270), (367.5,270), (547,267), (783,270)
# - diameters: 35, 75, 134, 168
# - follow chain:
#   afbeda0d -> 2e680355 -> 9567f4d6 -> 9cb9970d -> cursor
# - follow params: dampingFactor=30 (except cursor target node uses 1), resetSpeed=5


@dataclass
class CircleNode:
    node_id: str
    base_x: float
    base_y: float
    diameter: float
    target_id: str  # another node id or "cursor"
    damping_factor: float
    reset_speed: float
    max_delta: float
    stroke_color: QColor
    stroke_width: float
    fill_color: QColor | None = None
    reset_on_pointer_leave: bool = True
    offset_x: float = 0.0
    offset_y: float = 0.0

    def _alpha(self, inside: bool) -> float:
        if inside:
            return max(0.01, min(1.0, 1.0 / (self.damping_factor + 1.0)))
        return max(0.01, min(1.0, 1.0 / (self.reset_speed + 1.0)))

    def _clamp_delta(self, x: float, y: float) -> tuple[float, float]:
        if self.max_delta <= 0:
            return x, y
        dist = math.hypot(x, y)
        if dist == 0 or dist <= self.max_delta:
            return x, y
        k = self.max_delta / dist
        return x * k, y * k

    def update(
        self,
        inside: bool,
        cursor_local: QPointF,
        target_node: CircleNode | None,
    ) -> None:
        if not inside and self.reset_on_pointer_leave:
            desired_x, desired_y = 0.0, 0.0
        elif self.target_id == "cursor":
            dx = cursor_local.x() - self.base_x
            dy = cursor_local.y() - self.base_y
            desired_x, desired_y = self._clamp_delta(dx, dy)
        else:
            if target_node is None:
                desired_x, desired_y = 0.0, 0.0
            else:
                # Follow target's absolute center in scene space.
                # This reproduces the "catch up then overlap" behavior.
                target_abs_x = target_node.base_x + target_node.offset_x
                target_abs_y = target_node.base_y + target_node.offset_y
                dx = target_abs_x - self.base_x
                dy = target_abs_y - self.base_y
                desired_x, desired_y = self._clamp_delta(dx, dy)

        alpha = self._alpha(inside)
        self.offset_x += (desired_x - self.offset_x) * alpha
        self.offset_y += (desired_y - self.offset_y) * alpha

    def draw(self, painter: QPainter, frame: QRectF, scale: float) -> None:
        cx = frame.left() + (self.base_x + self.offset_x) * scale
        cy = frame.top() + (self.base_y + self.offset_y) * scale
        radius = (self.diameter * 0.5) * scale
        rect = QRectF(cx - radius, cy - radius, radius * 2, radius * 2)

        if self.fill_color is None:
            painter.setBrush(Qt.BrushStyle.NoBrush)
        else:
            painter.setBrush(self.fill_color)

        painter.setPen(QPen(self.stroke_color, self.stroke_width * scale))
        painter.drawEllipse(rect)

    @property
    def offset_point(self) -> QPointF:
        return QPointF(self.offset_x, self.offset_y)


class NativeHanaPreview(QWidget):
    FRAME_W = 960.0
    FRAME_H = 540.0

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("PyQt6 Native Rebuild - test.html reference")
        self.resize(1280, 800)
        self.setMouseTracking(True)

        self.pointer = QPointF(self.width() * 0.5, self.height() * 0.5)
        self.nodes_order = [
            "9cb9970d-020b-4eae-99d1-38fd3a230887",
            "9567f4d6-31eb-4c5b-a757-a3b568554040",
            "2e680355-95dc-4038-acca-707a611300b8",
            "afbeda0d-bfd3-4d11-ba82-8792ba2ce47c",
        ]
        self.nodes = {
            # Largest circle: target cursor, dampingFactor=1
            "9cb9970d-020b-4eae-99d1-38fd3a230887": CircleNode(
                node_id="9cb9970d-020b-4eae-99d1-38fd3a230887",
                base_x=783.0,
                base_y=270.0,
                diameter=168.0,
                target_id="cursor",
                damping_factor=1.0,
                reset_speed=5.0,
                max_delta=0.0,
                stroke_color=QColor(255, 255, 255),
                stroke_width=2.0,
                fill_color=None,
            ),
            # Follow largest
            "9567f4d6-31eb-4c5b-a757-a3b568554040": CircleNode(
                node_id="9567f4d6-31eb-4c5b-a757-a3b568554040",
                base_x=547.0,
                base_y=267.0,
                diameter=134.0,
                target_id="9cb9970d-020b-4eae-99d1-38fd3a230887",
                damping_factor=30.0,
                reset_speed=5.0,
                max_delta=0.0,
                stroke_color=QColor(255, 255, 255),
                stroke_width=2.0,
                fill_color=None,
            ),
            # Follow previous
            "2e680355-95dc-4038-acca-707a611300b8": CircleNode(
                node_id="2e680355-95dc-4038-acca-707a611300b8",
                base_x=367.5,
                base_y=270.0,
                diameter=75.0,
                target_id="9567f4d6-31eb-4c5b-a757-a3b568554040",
                damping_factor=30.0,
                reset_speed=5.0,
                max_delta=0.0,
                stroke_color=QColor(255, 255, 255),
                stroke_width=2.0,
                fill_color=None,
            ),
            # Smallest: dark fill + white stroke, follow previous
            "afbeda0d-bfd3-4d11-ba82-8792ba2ce47c": CircleNode(
                node_id="afbeda0d-bfd3-4d11-ba82-8792ba2ce47c",
                base_x=198.0,
                base_y=270.0,
                diameter=35.0,
                target_id="2e680355-95dc-4038-acca-707a611300b8",
                damping_factor=30.0,
                reset_speed=5.0,
                max_delta=0.0,
                stroke_color=QColor(255, 255, 255),
                stroke_width=2.0,
                fill_color=QColor(0, 0, 0, 153),
            ),
        }

        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        self.timer.start(16)

    def _frame_rect_and_scale(self) -> tuple[QRectF, float]:
        scale = min(self.width() / self.FRAME_W, self.height() / self.FRAME_H)
        w = self.FRAME_W * scale
        h = self.FRAME_H * scale
        x = (self.width() - w) * 0.5
        y = (self.height() - h) * 0.5
        return QRectF(x, y, w, h), scale

    def _tick(self) -> None:
        frame, scale = self._frame_rect_and_scale()
        inside = frame.contains(self.pointer)
        local = QPointF(
            (self.pointer.x() - frame.left()) / scale,
            (self.pointer.y() - frame.top()) / scale,
        )

        for node_id in self.nodes_order:
            node = self.nodes[node_id]
            if node.target_id == "cursor":
                target_node = None
            else:
                target_node = self.nodes[node.target_id]
            node.update(inside, local, target_node)

        self.update()

    def mouseMoveEvent(self, event) -> None:  # type: ignore[override]
        self.pointer = event.position()
        super().mouseMoveEvent(event)

    def leaveEvent(self, event) -> None:  # type: ignore[override]
        self.pointer = QPointF(-10000.0, -10000.0)
        super().leaveEvent(event)

    def paintEvent(self, event) -> None:  # type: ignore[override]
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.fillRect(self.rect(), QColor(0, 0, 0))  # page background

        frame, scale = self._frame_rect_and_scale()
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(0, 0, 0))  # frame fill
        painter.drawRect(frame)

        for node_id in reversed(self.nodes_order):
            self.nodes[node_id].draw(painter, frame, scale)


def main() -> int:
    app = QApplication(sys.argv)
    window = NativeHanaPreview()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
