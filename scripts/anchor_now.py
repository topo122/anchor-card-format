#!/usr/bin/env python3
"""Anchor の Mac 版が書き出す「いまのカード」を見張る（SPEC §18.5）。まとめを作る番になったら1行出す。"""
import json
import pathlib
import time

HOME = pathlib.Path.home()
# .dmg 版と Mac App Store 版（サンドボックス）で置き場が違う。新しく書かれた方を読む
PATHS = [HOME / ".anchor/now.json", HOME / "Library/Containers/com.zenarticle.anchor/Data/.anchor/now.json"]


def newest():
    found = []
    for p in PATHS:
        try:
            found.append((p.stat().st_mtime, p))
        except OSError:
            pass
    return max(found)[1] if found else None


def wants(card: dict) -> bool:
    mode, event = card.get("artifact", "flip"), card.get("event")
    return (mode, event) in {("show", "show"), ("flip", "flip")} or (
        mode == "again" and event == "grade" and card.get("grade") == 1)


def happened(card: dict) -> list:
    """このファイルが伝える出来事を古い順に。

    採点の記録は、次のカードが出た瞬間に上書きされる。アプリが次の記録に `lastGrade` として添えるので、そこからも拾う。
    """
    before = card.get("lastGrade")
    return ([before] if isinstance(before, dict) else []) + [card]


def main() -> None:
    print("READY", flush=True)
    known, first = [], True
    while True:
        path = newest()
        if path:
            try:
                card = json.loads(path.read_text())
                keys = []
                for c in happened(card):
                    key = tuple(c.get(k) for k in ("event", "grade", "id", "at"))
                    keys.append(key)
                    if key not in known and not first and wants(c):
                        print("MAKE\t" + json.dumps(c, ensure_ascii=False), flush=True)
                known = keys
            except (OSError, ValueError, AttributeError):
                pass
        first = False
        time.sleep(1)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
