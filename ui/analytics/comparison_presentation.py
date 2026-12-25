"""Reusable card and chart presentation for the comparison dashboard."""

from __future__ import annotations

from typing import Mapping, Optional

from PySide6 import QtCore, QtWidgets

from .chart_widgets import AnalyticsChart, ChartSeries
from .comparison_data import PitcherStats, format_metric
from ui.themes import get_style_manager, polish_form_controls


class PitcherComparisonCard(QtWidgets.QFrame):
    """Card showing a single pitcher's stats for comparison."""

    remove_requested = QtCore.Signal(str)

    def __init__(
        self,
        stats: PitcherStats,
        parent: Optional[QtWidgets.QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self._stats = stats
        from ui.themes import get_style_manager

        self._theme = get_style_manager().theme
        self._build_ui()
        self._apply_style()

    def _build_ui(self) -> None:
        header_layout = QtWidgets.QHBoxLayout()
        name_label = QtWidgets.QLabel(self._stats.display_name)
        name_label.setTextFormat(QtCore.Qt.TextFormat.PlainText)
        name_label.setObjectName("comparison_card_name")

        remove_btn = QtWidgets.QPushButton("X")
        remove_btn.setObjectName("comparison_card_remove")
        remove_btn.setAccessibleName(f"Remove {self._stats.display_name} from comparison")
        remove_btn.setToolTip(f"Remove {self._stats.display_name}")
        remove_btn.setMinimumSize(self._theme.button_height_sm, self._theme.button_height_sm)
        remove_btn.setAccessibleDescription("Remove this player from the browsed comparison only.")
        remove_btn.clicked.connect(lambda: self.remove_requested.emit(self._stats.pitcher_id))

        header_layout.addWidget(name_label)
        header_layout.addStretch()
        header_layout.addWidget(remove_btn)

        stats_layout = QtWidgets.QGridLayout()
        rows = (
            ("Session mean speed (mph):", format_metric(self._stats.avg_velocity)),
            ("Maximum speed (mph):", format_metric(self._stats.max_velocity)),
            ("Session mean strike %:", format_metric(self._stats.avg_strike_pct, scale=100)),
            ("Recorded consistency %:", format_metric(self._stats.avg_consistency, scale=100)),
            ("Sessions:", f"{self._stats.sessions_count}"),
            ("Total Pitches:", f"{self._stats.total_pitches}"),
        )
        for row, (label_text, value_text) in enumerate(rows):
            stats_layout.addWidget(self._create_stat_label(label_text), row, 0)
            stats_layout.addWidget(self._create_stat_value(value_text), row, 1)

        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(
            self._theme.margin_normal,
            self._theme.margin_normal,
            self._theme.margin_normal,
            self._theme.margin_normal,
        )
        layout.addLayout(header_layout)
        layout.addLayout(stats_layout)
        layout.addStretch()
        self.setMinimumWidth(self._theme.button_height_lg * 4)

    @staticmethod
    def _create_stat_label(text: str) -> QtWidgets.QLabel:
        label = QtWidgets.QLabel(text)
        label.setObjectName("comparison_stat_label")
        return label

    @staticmethod
    def _create_stat_value(text: str) -> QtWidgets.QLabel:
        label = QtWidgets.QLabel(text)
        label.setObjectName("comparison_stat_value")
        return label

    def _apply_style(self) -> None:
        sm = get_style_manager()
        sm.style_panel(self)
        for label in self.findChildren(QtWidgets.QLabel):
            sm.style_label(label, "sectionTitle" if label.objectName() == "comparison_card_name" else "muted")
        polish_form_controls(self)

    @property
    def stats(self) -> PitcherStats:
        """Get pitcher stats."""
        return self._stats


class ComparisonChartPresenter:
    """Render comparison data into the dashboard's Qt charts."""

    def __init__(
        self,
        theme,
        velocity_chart: AnalyticsChart,
        accuracy_chart: AnalyticsChart,
    ) -> None:
        self._theme = theme
        self._velocity_chart = velocity_chart
        self._accuracy_chart = accuracy_chart

    def update(self, stats_by_id: Mapping[str, PitcherStats]) -> None:
        """Refresh both charts from the ordered pitcher mapping."""
        stats = list(stats_by_id.values())
        self._update_velocity(stats)
        self._update_accuracy(stats)

    def _update_velocity(self, stats: list[PitcherStats]) -> None:
        names = [item.display_name for item in stats]
        series = [ChartSeries("Avg", tuple(item.avg_velocity for item in stats), self._theme.chart_blue),
                  ChartSeries("Max", tuple(item.max_velocity for item in stats), self._theme.chart_green)]
        self._velocity_chart.set_bars(names, series, ylabel="Velocity (mph)", empty="Add pitchers to compare")

    def _update_accuracy(self, stats: list[PitcherStats]) -> None:
        names = [item.display_name for item in stats]
        values = tuple(item.avg_strike_pct * 100 if item.avg_strike_pct is not None else None for item in stats)
        series = [ChartSeries("Strike %", values, self._theme.chart_blue)]
        self._accuracy_chart.set_bars(names, series, ylabel="Session mean strike %", empty="Add pitchers to compare",
                                      maximum=100)
