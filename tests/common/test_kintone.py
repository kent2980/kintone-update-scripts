import io
import json
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

from common import kintone


class KintoneTests(unittest.TestCase):
    @patch("common.kintone.urlopen")
    def test_api_request(self, open_url):
        open_url.return_value.__enter__.return_value = io.BytesIO(b'{"id":"c1"}')
        self.assertEqual(kintone.api_request("example.cybozu.com", "token", "POST",
            "/k/v1/records/cursor.json", payload={"app": 968}), {"id": "c1"})
        request = open_url.call_args.args[0]
        self.assertEqual(request.full_url, "https://example.cybozu.com/k/v1/records/cursor.json")
        self.assertEqual(request.get_method(), "POST")
        self.assertEqual(request.get_header("X-cybozu-api-token"), "token")
        self.assertEqual(json.loads(request.data), {"app": 968})

    @patch("common.kintone.urlopen")
    def test_api_http_error(self, open_url):
        open_url.side_effect = HTTPError("https://example.cybozu.com", 403, "Forbidden", {},
                                        io.BytesIO(b'{"code":"GAIA","message":"denied"}'))
        with self.assertRaisesRegex(kintone.KintoneApiError, "403 GAIA denied"):
            kintone.api_request("example.cybozu.com", "token", "GET", "/k/v1/records/cursor.json")

    @patch("common.kintone.api_request")
    def test_fetch_pages(self, api):
        first = [{"id": str(i)} for i in range(500)]
        second = [{"id": "500"}]
        api.side_effect = [{"id": "c1"}, {"records": first, "next": True},
                           {"records": second, "next": False}]
        self.assertEqual(len(kintone.fetch_all_records("example.cybozu.com", 968, "token", ["ライン名"])), 501)
        self.assertEqual([c.args[2] for c in api.call_args_list], ["POST", "GET", "GET"])
        self.assertEqual(api.call_args_list[0].kwargs["payload"]["size"], 500)

    @patch("common.kintone.api_request")
    def test_fetch_empty(self, api):
        api.side_effect = [{"id": "c1"}, {"records": [], "next": False}]
        self.assertEqual(kintone.fetch_all_records("example.cybozu.com", 968, "token", []), [])

    @patch("common.kintone.api_request")
    def test_cursor_cleanup(self, api):
        api.side_effect = [{"id": "c1"}, kintone.KintoneApiError("failed"), {}]
        with self.assertRaises(kintone.KintoneApiError):
            kintone.fetch_all_records("example.cybozu.com", 968, "token", ["ライン名"])
        self.assertEqual(api.call_args_list[-1].args[2], "DELETE")

    @patch("common.kintone.api_request")
    def test_batches(self, api):
        records = [{"id": str(i)} for i in range(101)]
        for count, sizes in [(0, []), (1, [1]), (100, [100]), (101, [100, 1])]:
            api.reset_mock()
            self.assertEqual(kintone.update_records("example.cybozu.com", 936, "token", records[:count]), count)
            self.assertEqual([len(c.kwargs["payload"]["records"]) for c in api.call_args_list], sizes)
            self.assertTrue(all(c.args[2] == "PUT" and c.kwargs["payload"]["app"] == 936 for c in api.call_args_list))

    @patch("common.kintone.api_request")
    def test_update_failure(self, api):
        api.side_effect = [{}, kintone.KintoneApiError("failed")]
        with self.assertRaisesRegex(kintone.KintoneApiError, "100"):
            kintone.update_records("example.cybozu.com", 936, "token", [{"id": str(i)} for i in range(201)])
        self.assertEqual(api.call_count, 2)
