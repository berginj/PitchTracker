"""Qt-native analytics charts with explicit data gaps and a text equivalent."""

from __future__ import annotations

from dataclasses import dataclass
from math import isfinite

from PySide6 import QtCharts, QtCore, QtGui, QtWidgets

from ui.themes import get_style_manager


@dataclass(frozen=True)
class ChartSeries:
    """One labeled set of values; None is a gap, never a zero."""

    label: str
    values: tuple[float | None, ...]
    color: str


class AnalyticsChart(QtCharts.QChartView):
    """Render line and bar charts without a separate image/plotting dependency."""

    def __init__(self, parent: QtWidgets.QWidget | None = None) -> None:
        super().__init__(parent)
        self._chart = QtCharts.QChart()
        self._chart.legend().setVisible(False)
        self._chart.setMargins(QtCore.QMargins(8, 8, 8, 8))
        self._chart.setAnimationOptions(QtCharts.QChart.AnimationOption.NoAnimation)
        self._chart.setBackgroundRoundness(0)
        self.setChart(self._chart)
        self.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        self.series_data: tuple[ChartSeries, ...] = ()
        self.categories: tuple[str, ...] = ()
        self._style()

    def _style(self) -> None:
        theme = get_style_manager().theme
        self._chart.setBackgroundBrush(QtGui.QBrush(QtGui.QColor(theme.surface_base)))
        self._chart.setPlotAreaBackgroundBrush(QtGui.QBrush(QtGui.QColor(theme.chart_background)))
        self._chart.setPlotAreaBackgroundVisible(True)
        self._chart.setTitleBrush(QtGui.QBrush(QtGui.QColor(theme.text_secondary)))
        self._chart.legend().setLabelColor(QtGui.QColor(theme.text_secondary))
        self._chart.legend().setAlignment(QtCore.Qt.AlignmentFlag.AlignBottom)

    def set_lines(self, series: list[ChartSeries], *, xlabel: str, ylabel: str, empty: str) -> None:
        """Draw separate contiguous segments so missing pitches stay missing."""
        self._reset(series, ())
        finite = [value for item in series for value in item.values if value is not None and isfinite(value)]
        if not finite:
            self._chart.setTitle(empty)
            return
        self._chart.legend().setVisible(bool(series))
        for item in series:
            if not any(value is not None and isfinite(value) for value in item.values):
                continue
            self._add_line_segments(item)
        x = QtCharts.QValueAxis()
        x.setRange(1, max(2, max(len(item.values) for item in series)))
        x.setLabelFormat("%d")
        x.setTickCount(min(6, max(2, max(len(item.values) for item in series))))
        y = QtCharts.QValueAxis()
        minimum, maximum = min(finite), max(finite)
        span = max(1, (maximum - minimum) * .1)
        y.setRange(minimum - span, maximum + span)
        self._add_axes(x, y, xlabel, ylabel)

    def set_bars(self, categories: list[str], series: list[ChartSeries], *,
                 ylabel: str, empty: str, maximum: float | None = None) -> None:
        """Draw grouped bars; retain unavailable categories in the chart title."""
        self._reset(series, tuple(categories))
        if not categories:
            self._chart.setTitle(empty)
            return
        finite = [value for item in series for value in item.values if value is not None and isfinite(value)]
        bars = QtCharts.QBarSeries()
        for item in series:
            bar = QtCharts.QBarSet(item.label)
            bar.setColor(QtGui.QColor(item.color))
            for value in item.values:
                bar.append(value if value is not None and isfinite(value) else 0)
            bars.append(bar)
        self._chart.addSeries(bars)
        self._chart.legend().setVisible(len(series) > 1)
        x = QtCharts.QBarCategoryAxis()
        x.append(categories)
        x.setLabelsAngle(-35)
        y = QtCharts.QValueAxis()
        y.setRange(0, maximum if maximum is not None else max(1, max(finite, default=1) * 1.1))
        self._add_axes(x, y, "", ylabel)
        missing = [name for index, name in enumerate(categories)
                   if not any(value is not None and isfinite(value)
                              for item in series if index < len(item.values) for value in (item.values[index],))]
        if missing:
            self._chart.setTitle("Unavailable: " + ", ".join(missing))

    def _reset(self, series: list[ChartSeries], categories: tuple[str, ...]) -> None:
        self._chart.removeAllSeries()
        for axis in self._chart.axes():
            self._chart.removeAxis(axis)
        self._chart.setTitle("")
        self._chart.legend().setVisible(False)
        self.series_data = tuple(series)
        self.categories = categories

    def _add_line_segments(self, item: ChartSeries) -> None:
        segment: QtCharts.QLineSeries | None = None
        first = True
        for index, value in enumerate(item.values, 1):
            if value is None or not isfinite(value):
                segment = None
                continue
            if segment is None:
                segment = QtCharts.QLineSeries()
                segment.setName(item.label)
                segment.setColor(QtGui.QColor(item.color))
                segment.setPointsVisible(True)
                segment.setMarkerSize(7)
                self._chart.addSeries(segment)
                if not first:
                    for marker in self._chart.legend().markers(segment):
                        marker.setVisible(False)
                first = False
            segment.append(index, value)

    def _add_axes(self, x: QtCharts.QAbstractAxis, y: QtCharts.QAbstractAxis, xlabel: str, ylabel: str) -> None:
        theme = get_style_manager().theme
        for axis, title in ((x, xlabel), (y, ylabel)):
            axis.setTitleText(title)
            axis.setLabelsColor(QtGui.QColor(theme.text_secondary))
            axis.setTitleBrush(QtGui.QBrush(QtGui.QColor(theme.text_secondary)))
            axis.setLinePenColor(QtGui.QColor(theme.border_glass))
            axis.setGridLineColor(QtGui.QColor(theme.border_glass))
            self._chart.addAxis(axis, QtCore.Qt.AlignmentFlag.AlignBottom if axis is x
                                else QtCore.Qt.AlignmentFlag.AlignLeft)
            for series in self._chart.series():
                series.attachAxis(axis)
