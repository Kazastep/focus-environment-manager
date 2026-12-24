import unittest
from datetime import timedelta, timezone

from session_logic import COLUMNS, find_active_session_id, sessions_table

MSK = timezone(timedelta(hours=3))


def make(session_id, started, ended=None, name=None):
    return {
        "session_id": session_id,
        "user_id": 1,
        "name": name,
        "started_at": started,
        "ended_at": ended,
    }


class FindActiveSessionIdTest(unittest.TestCase):
    def test_no_sessions(self):
        self.assertIsNone(find_active_session_id([]))

    def test_all_finished(self):
        sessions = [make(1, "2026-12-18T10:00:00", "2026-12-18T11:00:00")]
        self.assertIsNone(find_active_session_id(sessions))

    def test_returns_active_session(self):
        sessions = [
            make(1, "2026-12-18T10:00:00", "2026-12-18T11:00:00"),
            make(2, "2026-12-18T12:00:00"),
        ]
        self.assertEqual(find_active_session_id(sessions), 2)


class SessionsTableTest(unittest.TestCase):
    def test_empty_returns_columns(self):
        df = sessions_table([], MSK)
        self.assertEqual(list(df.columns), COLUMNS)
        self.assertTrue(df.empty)

    def test_newest_first(self):
        sessions = [
            make(1, "2026-12-18T10:00:00", "2026-12-18T11:00:00", "a"),
            make(2, "2026-12-18T12:00:00", None, "b"),
        ]
        df = sessions_table(sessions, MSK)
        self.assertEqual(list(df["Название"]), ["b", "a"])

    def test_status(self):
        sessions = [
            make(1, "2026-12-18T10:00:00", "2026-12-18T11:00:00", "a"),
            make(2, "2026-12-18T12:00:00", None, "b"),
        ]
        df = sessions_table(sessions, MSK)
        self.assertEqual(list(df["Статус"]), ["активна", "завершена"])

    def test_utc_converted_to_local_time(self):
        sessions = [make(1, "2026-12-18T10:00:00", None, "x")]
        df = sessions_table(sessions, MSK)
        self.assertEqual(df["Начало"].iloc[0].hour, 13)

    def test_missing_name_shows_dash(self):
        sessions = [make(1, "2026-12-18T10:00:00", None, None)]
        df = sessions_table(sessions, MSK)
        self.assertEqual(df["Название"].iloc[0], "—")


if __name__ == "__main__":
    unittest.main()