"""Generate portable PNG report charts from OpenCV, without Pillow or Qt."""

from __future__ import annotations

import base64
from dataclasses import dataclass
from math import isfinite

import cv2
import numpy as np


@dataclass(frozen=True)
class ChartPoint:
    """A numeric point with an optional series label."""

    x: float
    y: float
    label: str = ""


BLACK = (32, 32, 32)
GRID = (220, 220, 220)
BLUE = (170, 95, 28)
COLORS = (BLUE, (35, 125, 255), (35, 155, 35), (45, 40, 200), (170, 75, 150))


class ReportChart:
    """Small chart renderer for offline HTML reports."""

    def __init__(self, title: str, width: int = 800, height: int = 500) -> None:
        self.width, self.height = width, height
        self.image = np.full((height, width, 3), 255, dtype=np.uint8)
        self.left, self.top, self.right, self.bottom = 90, 75, width - 65, height - 75
        self.text(title, (width // 2, 35), .75, center=True)

    def text(self, text: str, position: tuple[int, int], size: float = .5, *,
             color: tuple[int, int, int] = BLACK, center: bool = False) -> None:
        if center:
            (width, _), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, size, 1)
            position = (position[0] - width // 2, position[1])
        cv2.putText(self.image, text, position, cv2.FONT_HERSHEY_SIMPLEX, size, color, 1, cv2.LINE_AA)

    def axes(self, xlabel: str, ylabel: str) -> None:
        cv2.line(self.image, (self.left, self.top), (self.left, self.bottom), BLACK, 1)
        cv2.line(self.image, (self.left, self.bottom), (self.right, self.bottom), BLACK, 1)
        self.text(xlabel, ((self.left + self.right) // 2, self.height - 22), center=True)
        self.text(ylabel, (15, 30), .45)

    def grid(self, x_values: list[float], y_values: list[float]) -> None:
        for index in range(len(x_values)):
            x = self.left + round(index * (self.right - self.left) / max(1, len(x_values) - 1))
            cv2.line(self.image, (x, self.top), (x, self.bottom), GRID, 1)
            self.text(f"{x_values[index]:g}", (x, self.bottom + 25), .45, center=True)
        for index in range(len(y_values)):
            y = self.bottom - round(index * (self.bottom - self.top) / max(1, len(y_values) - 1))
            cv2.line(self.image, (self.left, y), (self.right, y), GRID, 1)
            self.text(f"{y_values[index]:g}", (self.left - 10, y + 5), .45, center=True)

    def position(self, x: float, y: float, x_range: tuple[float, float], y_range: tuple[float, float]) -> tuple[int, int]:
        px = self.left + round((x - x_range[0]) / (x_range[1] - x_range[0]) * (self.right - self.left))
        py = self.bottom - round((y - y_range[0]) / (y_range[1] - y_range[0]) * (self.bottom - self.top))
        return px, py

    def encode(self) -> str:
        success, data = cv2.imencode(".png", self.image)
        if not success:
            raise RuntimeError("Could not encode the pattern analysis chart as PNG")
        return "data:image/png;base64," + base64.b64encode(data.tobytes()).decode("ascii")


def _range(values: list[float]) -> tuple[float, float]:
    finite = [value for value in values if isfinite(value)]
    if not finite:
        return 0, 1
    minimum, maximum = min(finite), max(finite)
    margin = max(1, (maximum - minimum) * .1)
    return minimum - margin, maximum + margin


def _ticks(bounds: tuple[float, float]) -> list[float]:
    return [bounds[0] + (bounds[1] - bounds[0]) * index / 4 for index in range(5)]


def velocity_chart(values: list[float]) -> str:
    """Render speed by pitch number, retaining data order."""
    chart = ReportChart("Velocity Analysis")
    x_bounds = (1, max(2, len(values)))
    y_bounds = _range(values)
    chart.axes("Pitch Number", "Velocity (mph)")
    chart.grid(list(range(1, max(2, len(values)) + 1)) if len(values) <= 6 else _ticks(x_bounds), _ticks(y_bounds))
    previous = None
    for index, value in enumerate(values, 1):
        if not isfinite(value):
            previous = None
            continue
        point = chart.position(index, value, x_bounds, y_bounds)
        if previous is not None:
            cv2.line(chart.image, previous, point, BLUE, 2, cv2.LINE_AA)
        cv2.circle(chart.image, point, 4, BLUE, -1, cv2.LINE_AA)
        previous = point
    return chart.encode()


def movement_chart(points: list[ChartPoint]) -> str:
    """Render movement by pitch type, preserving group labels and origin."""
    chart = ReportChart("Movement Profile")
    x_bounds = _range([point.x for point in points])
    y_bounds = _range([point.y for point in points])
    chart.axes("Horizontal Break (in)", "Vertical Break (in)")
    chart.grid(_ticks(x_bounds), _ticks(y_bounds))
    if x_bounds[0] <= 0 <= x_bounds[1]:
        x, _ = chart.position(0, 0, x_bounds, y_bounds)
        cv2.line(chart.image, (x, chart.top), (x, chart.bottom), BLACK, 1)
    if y_bounds[0] <= 0 <= y_bounds[1]:
        _, y = chart.position(0, 0, x_bounds, y_bounds)
        cv2.line(chart.image, (chart.left, y), (chart.right, y), BLACK, 1)
    labels = list(dict.fromkeys(point.label for point in points))
    for point in points:
        if not isfinite(point.x) or not isfinite(point.y):
            continue
        color = COLORS[labels.index(point.label) % len(COLORS)]
        cv2.circle(chart.image, chart.position(point.x, point.y, x_bounds, y_bounds), 6, color, -1, cv2.LINE_AA)
    for index, label in enumerate(labels[:5]):
        chart.text(label, (chart.left + index * 130, chart.height - 45), .4, color=COLORS[index % len(COLORS)])
    return chart.encode()


def strike_zone_chart(counts: list[list[int]]) -> str:
    """Render a 3x3 heatmap with exact counts and a readable legend."""
    chart = ReportChart("Strike Zone Distribution", 600, 600)
    width, height = 360, 360
    left, top = (chart.width - width) // 2, 100
    maximum = max(1, max(map(max, counts)))
    for row, values in enumerate(counts):
        for col, value in enumerate(values):
            x, y = left + col * 120, top + row * 120
            intensity = round(180 * value / maximum)
            cv2.rectangle(chart.image, (x, y), (x + 120, y + 120), (255 - intensity, 255 - intensity // 2, 255), -1)
            cv2.rectangle(chart.image, (x, y), (x + 120, y + 120), BLACK, 1)
            chart.text(str(value), (x + 60, y + 65), .7, center=True)
    for index, label in enumerate(("Outside", "Middle", "Inside")):
        chart.text(label, (left + index * 120 + 60, top + height + 30), .5, center=True)
    for index, label in enumerate(("High", "Middle", "Low")):
        chart.text(label, (left - 15, top + index * 120 + 65), .45, center=True)
    chart.text("Pitch count", (chart.width // 2, chart.height - 35), .5, center=True)
    return chart.encode()
