"""Тесты расчётов метрик в data_source.py.

Используем небольшие DataFrame, у которых результат известен заранее.
Так видно, что формулы считают то, что написано в docstring.
"""

import unittest

import pandas as pd

from data_source import (
    active_minutes,
    compute_metrics,
    count_switches,
    idle_minutes,
)


def make_events(rows: list[tuple]) -> pd.DataFrame:
    """Строит DataFrame из кортежей (session_id, app, state, duration)."""
    return pd.DataFrame(
        rows,
        columns=["session_id", "app", "state", "duration"],
    )


class ActiveAndIdleTest(unittest.TestCase):
    def test_active_minutes_sums_non_idle_seconds(self):
        df = make_events([
            (1, "Code.exe", "active", 120),
            (1, "Chrome.exe", "active", 60),
            (1, "Code.exe", "idle", 600),
        ])
        self.assertEqual(active_minutes(df), 3.0)

    def test_idle_minutes_sums_idle_seconds(self):
        df = make_events([
            (1, "Code.exe", "active", 120),
            (1, "Code.exe", "idle", 600),
        ])
        self.assertEqual(idle_minutes(df), 10.0)


class CountSwitchesTest(unittest.TestCase):
    def test_app_change_counts_as_switch(self):
        df = make_events([
            (1, "Code.exe", "active", 10),
            (1, "Chrome.exe", "active", 10),
        ])
        self.assertEqual(count_switches(df), 1)

    def test_idle_between_same_app_is_not_switch(self):
        df = make_events([
            (1, "Code.exe", "active", 10),
            (1, "Code.exe", "idle", 300),
            (1, "Code.exe", "active", 10),
        ])
        self.assertEqual(count_switches(df), 0)

    def test_switch_across_idle_is_counted(self):
        df = make_events([
            (1, "Code.exe", "active", 10),
            (1, "Code.exe", "idle", 300),
            (1, "Chrome.exe", "active", 10),
        ])
        self.assertEqual(count_switches(df), 1)

    def test_sessions_are_independent(self):
        df = make_events([
            (1, "Code.exe", "active", 10),
            (2, "Chrome.exe", "active", 10),
        ])
        self.assertEqual(count_switches(df), 0)


class ComputeMetricsTest(unittest.TestCase):
    def test_idle_ratio_is_zero_without_data(self):
        df = make_events([])
        metrics = compute_metrics(df)
        self.assertEqual(metrics["idle_ratio"], 0.0)
        self.assertEqual(metrics["switches"], 0)

    def test_idle_ratio_is_idle_share(self):
        df = make_events([
            (1, "Code.exe", "active", 300),
            (1, "Code.exe", "idle", 100),
        ])
        metrics = compute_metrics(df)
        self.assertAlmostEqual(metrics["idle_ratio"], 0.25)


if __name__ == "__main__":
    unittest.main()