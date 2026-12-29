import unittest

from jobs.sync_leader_968_to_936 import logic
from .fixtures import rec


class SyncTests(unittest.TestCase):
    def test_normalization(self):
        for line, expected in [("A29", "A29"), ("AT29", "A29"), ("AT01", "A01"),
                               ("GC01", "GC01"), ("AT29X", "AT29X"), ("", "")]:
            self.assertEqual(logic.normalize_line_name(line), expected)

    def test_matching_and_multiple_users(self):
        leaders = logic.build_leader_map([rec("A29", ["u1", "u2"]), rec("GC01", ["u3"])], "ライン名", "リーダー")
        targets = [rec("A29", [], "1"), rec("AT29", ["old"], "2"),
                   rec("A38", [], "3"), rec("GC01", [], "4"), rec("", [], "5")]
        result = logic.build_update_records(targets, leaders, "ライン名", "リーダー")
        self.assertEqual([x["id"] for x in result], ["1", "2", "4"])
        self.assertEqual(result[0], {"id": "1", "revision": "2", "record": {
            "リーダー": {"value": [{"code": "u1"}, {"code": "u2"}]}}})

    def test_skip_same_or_reordered(self):
        leaders = {"A29": ["u1", "u2"]}
        self.assertEqual(logic.build_update_records([rec("A29", ["u1", "u2"]),
            rec("AT29", ["u2", "u1"])], leaders, "ライン名", "リーダー"), [])

    def test_clear(self):
        leaders = logic.build_leader_map([rec("A29", [])], "ライン名", "リーダー")
        self.assertEqual(logic.build_update_records([rec("AT29", ["u1"])],
            leaders, "ライン名", "リーダー")[0]["record"]["リーダー"]["value"], [])

    def test_duplicate(self):
        self.assertEqual(logic.build_leader_map([rec("A29", ["u1", "u2"]),
            rec("AT29", ["u2", "u1"])], "ライン名", "リーダー"), {"A29": ["u1", "u2"]})
        with self.assertRaises(ValueError):
            logic.build_leader_map([rec("A29", ["u1"]), rec("AT29", ["u2"])],
                                  "ライン名", "リーダー")

    def test_empty(self):
        self.assertEqual(logic.build_leader_map([], "ライン名", "リーダー"), {})
        self.assertEqual(logic.build_leader_map([rec("", ["u"]), rec(None, ["u"])], "ライン名", "リーダー"), {})
        self.assertEqual(logic.build_update_records([], {}, "ライン名", "リーダー"), [])
        self.assertEqual(logic.build_update_records([rec("A29", ["u"])], {}, "ライン名", "リーダー"), [])

    def test_invalid(self):
        with self.assertRaises(ValueError):
            logic.build_leader_map([{"ライン名": {"value": "A29"}}], "ライン名", "リーダー")
        with self.assertRaises(ValueError):
            logic.build_update_records([{"ライン名": {"value": "A29"}}], {"A29": ["u"]}, "ライン名", "リーダー")
