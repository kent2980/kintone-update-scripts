def rec(line, codes, id_="1"):
    return {
        "$id": {"value": id_},
        "$revision": {"value": "2"},
        "ライン名": {"value": line},
        "リーダー": {"type": "USER_SELECT", "value": [
            {"code": code, "name": code} for code in codes
        ]},
    }
