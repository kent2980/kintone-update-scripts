import re
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Config:
    domain: str
    tokens: dict[int, str]


def load_config(path: Path, app_ids: tuple[int, ...]) -> Config:
    """UTF-8の.envからドメインと指定アプリのAPIトークンを取得する。"""
    settings: dict[str, str] = {}
    for number, raw in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        key, separator, value = line.partition("=")
        key, value = key.strip(), value.strip()
        if not separator or not key:
            raise ValueError(f".envの{number}行目はKEY=VALUE形式で記述してください。")
        if len(value) >= 2 and value[0] in ('"', "'") and value[-1] == value[0]:
            value = value[1:-1]
        settings[key] = value

    token_keys = {app_id: f"KINTONE_API_TOKEN_{app_id}" for app_id in app_ids}
    keys = ("KINTONE_DOMAIN", *token_keys.values())
    missing = [key for key in keys if not settings.get(key)]
    if missing:
        raise ValueError(f".envの設定が不足しています: {', '.join(missing)}")
    domain = settings["KINTONE_DOMAIN"]
    if not re.fullmatch(r"[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+", domain):
        raise ValueError("KINTONE_DOMAINはhttps://やパスを含まないホスト名を指定してください。")
    for key in token_keys.values():
        if re.search(r"\s", settings[key]):
            raise ValueError(f"{key}に空白文字を含めないでください。")
    return Config(domain, {app_id: settings[key] for app_id, key in token_keys.items()})
