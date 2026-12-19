import json
import unittest
from unittest import mock

from lifetxt._ics_feed_plan import _IcsPlanError, _ics_feed_plan


def feed(name, variable, **overrides):
    data = {
        "name": name, "url_env": variable, "interval_minutes": 30,
        "tags": ["calendar"], "timezone": "Asia/Tokyo",
    }
    data.update(overrides)
    return data


def options(**overrides):
    data = {
        "enabled": True, "data_root": "/srv/lifetxt",
        "executable": "/opt/lifetxt/bin/lifetxt",
        "environment_file": "/etc/lifetxt/ics.env",
        "service_user": "lifetxt", "service_group": "lifetxt",
        "feeds": [feed("work", "WORK_ICS"), feed("home", "HOME_ICS")],
    }
    data.update(overrides)
    return data


class IcsFeedPlanTests(unittest.TestCase):
    def test_disabled_and_pure_multi_feed_plan(self):
        self.assertEqual(_ics_feed_plan()["feeds"], [])
        with mock.patch("builtins.open", side_effect=AssertionError("file write")), mock.patch(
            "subprocess.run", side_effect=AssertionError("process")
        ), mock.patch("os.getenv", side_effect=AssertionError("environment")):
            plan = _ics_feed_plan(**options(feeds=[
                feed("work", "WORK_ICS", timezone="UTC"), feed("home", "HOME_ICS")
            ]))
        self.assertFalse(plan["apply_allowed"])
        first, second = plan["feeds"]
        for key in ("service", "timer", "output", "cache"):
            self.assertNotEqual(first[key], second[key])
        self.assertFalse(first["service_preview"]["soft_delete_missing"])
        self.assertIn("integrate-feed-id-and-timezone-adapter", plan["preconditions"])
        self.assertNotIn("https://", json.dumps(plan))
        self.assertEqual(first["timer_preview"]["on_unit_active"], "30m")

    def test_reject_duplicate_and_unsafe_values_without_echo(self):
        cases = [
            {"feeds": []},
            {"feeds": [feed("work", "ONE"), feed("work", "TWO")]},
            {"feeds": [feed("work", "ONE"), feed("home", "ONE")]},
            {"feeds": [feed("../secret", "ONE")]},
            {"feeds": [feed("work", "https://secret")]},
            {"feeds": [feed("work", "ONE", interval_minutes=True)]},
            {"feeds": [feed("work", "ONE", interval_minutes=1441)]},
            {"feeds": [feed("work", "ONE", tags=["a", "a"])]},
            {"feeds": [feed("work", "ONE", tags=["a\nExecStart=secret"])]},
            {"feeds": [feed("work", "ONE", timezone="../secret")]},
            {"environment_file": "/etc/%h/secret"},
            {"data_root": "/srv/../secret"},
            {"executable": "/home/user/lifetxt"},
            {"service_user": "root"},
            {"enabled": "yes"},
        ]
        for overrides in cases:
            with self.subTest(overrides=overrides):
                with self.assertRaises(_IcsPlanError) as caught:
                    _ics_feed_plan(**options(**overrides))
                self.assertNotIn("secret", str(caught.exception))

    def test_existing_units_are_never_overwritten(self):
        for unit in ("lifetxt-sync-ics-work.service", "lifetxt-sync-ics-home.timer"):
            with self.assertRaises(_IcsPlanError):
                _ics_feed_plan(**options(existing_units=[unit]))
        plan = _ics_feed_plan(**options(existing_units=["lifetxt-sync-ics.service"]))
        self.assertEqual(len(plan["feeds"]), 2)

    def test_unknown_timezone_and_extra_fields_rejected(self):
        for item in (
            feed("work", "ONE", timezone="Invalid/Zone"),
            feed("work", "ONE", url="https://secret"),
        ):
            with self.assertRaises(_IcsPlanError):
                _ics_feed_plan(**options(feeds=[item]))


if __name__ == "__main__":
    unittest.main()
