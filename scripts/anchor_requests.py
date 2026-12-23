#!/usr/bin/env python3
"""Anchor アプリの「直してほしい」を受け取る（SPEC §18）。標準ライブラリだけ。

  anchor_requests.py watch  [--repo owner/name]            依頼が届くたびに1行出す（出しっぱなし）
  anchor_requests.py status ID STATE [--pr N] [--message …] アプリに進み具合を返す（--message - で標準入力から読む）

依頼は `anchor-requests` ブランチの requests/<id>.json、返事は status/<id>.json。
カードのブランチには何も書かない。変わっていないときの問い合わせは 304＝回数制限に数えられない。
"""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import http.client
import json
import os
import pathlib
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid

BRANCH = "anchor-requests"
API = "https://api.github.com"
STATES = ("received", "working", "question", "done", "failed")
CLOSED = ("done", "failed")
INTERVAL = 3.0
RESUME = dt.timedelta(hours=24)
ID_RE = re.compile(r"[0-9A-Za-z-]{8,64}\Z")


def die(message: str):
    """終わる理由も1行で出す。見張りの通知は標準出力の行だけなので、標準エラーでは気づけない。"""
    emit(f"ERROR\t{message}")
    sys.exit(1)


def emit(line: str) -> None:
    print(line, flush=True)


def run(*cmd: str) -> str:
    return subprocess.run(cmd, check=True, capture_output=True, text=True).stdout.strip()


def token() -> str:
    for name in ("GH_TOKEN", "GITHUB_TOKEN"):
        if os.environ.get(name):
            return os.environ[name]
    try:
        return run("gh", "auth", "token")
    except (OSError, subprocess.CalledProcessError):
        die("GitHub にログインしていません。`gh auth login` を実行してください。")


def slug_from_remote(url: str) -> str | None:
    m = re.search(r"github\.com[:/]([^/\s]+)/([^/\s]+?)(?:\.git)?/?\Z", url)
    return f"{m[1]}/{m[2]}" if m else None


def default_repo() -> str:
    try:
        slug = slug_from_remote(run("git", "remote", "get-url", "origin"))
    except (OSError, subprocess.CalledProcessError):
        slug = None
    if not slug:
        die("カードのリポジトリの中で実行するか、--repo owner/name を付けてください。")
    return slug


class GitHub:
    def __init__(self, repo: str, tok: str):
        self.repo, self.tok = repo, tok

    def call(self, method: str, path: str, body=None, etag: str | None = None):
        """(status, json, etag)。4xx も例外にせず返す。通信の失敗だけ URLError のまま投げる。"""
        req = urllib.request.Request(f"{API}/repos/{self.repo}/{path}".rstrip("/"), method=method,
                                     data=None if body is None else json.dumps(body).encode())
        req.add_header("Authorization", f"Bearer {self.tok}")
        req.add_header("Accept", "application/vnd.github+json")
        req.add_header("User-Agent", "anchor-requests")
        if etag:
            req.add_header("If-None-Match", etag)
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                raw = r.read()
                return r.status, json.loads(raw) if raw else None, r.headers.get("ETag")
        except urllib.error.HTTPError as e:
            raw = e.read()
            try:
                data = json.loads(raw)
            except ValueError:
                data = None
            return e.code, data, e.headers.get("ETag")

    def blob(self, sha: str):
        st, js, _ = self.call("GET", f"git/blobs/{sha}")
        if st != 200:
            raise urllib.error.URLError(f"blob {st}")
        return json.loads(base64.b64decode(js["content"]))

    def put(self, path: str, value: dict, message: str) -> None:
        """1ファイルを書く。並んで書いて負けたら（409/422）読み直してやり直す。"""
        content = base64.b64encode(json.dumps(value, ensure_ascii=False, indent=2).encode()).decode()
        st = js = None
        for attempt in range(5):
            st, js, _ = self.call("GET", f"contents/{path}?ref={BRANCH}")
            body = {"message": message, "content": content, "branch": BRANCH}
            if st == 200:
                body["sha"] = js["sha"]
            st, js, _ = self.call("PUT", f"contents/{path}", body)
            if st in (200, 201):
                return
            if st not in (409, 422):
                break
            time.sleep(0.5 * (attempt + 1))
        raise OSError(f"返事を書けませんでした（{st}）：{(js or {}).get('message', '')}")


def now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_time(s) -> dt.datetime | None:
    try:
        t = dt.datetime.fromisoformat(str(s).replace("Z", "+00:00"))
        return t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)
    except ValueError:
        return None


def valid_request(rid: str, req) -> bool:
    if not (isinstance(req, dict) and req.get("id") == rid and isinstance(req.get("card"), dict)):
        return False
    path = req["card"].get("path")
    # リポジトリの外を指す道は受けない
    return isinstance(path, str) and path != "" and not path.startswith(("/", "~")) and ".." not in re.split(r"[/\\]", path)


def expired(req: dict, at: dt.datetime) -> bool:
    """24時間を過ぎた依頼はアプリも待っていない（SPEC §18.3）。見えないところで直し始めない。"""
    asked = parse_time(req.get("at"))
    return asked is None or at - asked >= RESUME


def should_emit(req: dict, status: dict | None, first: bool, at: dt.datetime) -> str | None:
    """出す行の種類。返事の無い依頼は REQUEST。受けたまま終わっていないものは、見張り始めの1回だけ RESUME。

    本人に聞いている最中（question）は拾い直さない。答えが無いまま直し始めてしまう。
    """
    if expired(req, at):
        return None
    if status is None:
        return "REQUEST"
    return "RESUME" if first and status.get("state") in ("received", "working") else None


class Finished:
    """もう見なくてよい依頼の控え。見張りを始めるたびに昔の依頼を全部読み直さないため（この PC の中だけ）。"""

    def __init__(self, repo: str):
        self.path = pathlib.Path.home() / ".anchor" / f"finished-{repo.replace('/', '--')}"

    def load(self) -> set[str]:
        try:
            return set(self.path.read_text().split())
        except OSError:
            return set()

    def add(self, ids: list[str]) -> None:
        if not ids:
            return
        try:
            with self.path.open("a") as f:
                f.write("".join(f"{i}\n" for i in ids))
        except OSError:
            pass  # 控えが無くても、次に読み直すだけ


class Lock:
    """見張りは1リポジトリに1つ。後から始めたセッションが引き継ぎ、前の見張りは自分で終わる。"""

    def __init__(self, repo: str):
        self.path = pathlib.Path.home() / ".anchor" / f"watch-{repo.replace('/', '--')}"
        self.me = uuid.uuid4().hex

    def take(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(self.me)

    def mine(self) -> bool:
        try:
            return self.path.read_text() == self.me
        except OSError:
            return False


def scan(gh: GitHub, seen: set[str], first: bool, replying: set[str]) -> list[str]:
    """新しい依頼を出す。返すのは、もう二度と見なくてよい依頼の id。

    `replying` は返事を書きかけて、まだ出していない依頼。返事だけ届いて応答が切れると、次に読んだとき
    「受け取り済み」に見える。覚えておかないと、アプリは「届きました」のまま誰も直さない。
    """
    st, js, _ = gh.call("GET", f"git/trees/{BRANCH}?recursive=1")
    if st != 200:
        raise urllib.error.URLError(f"tree {st}")
    blobs = {e["path"]: e["sha"] for e in js["tree"] if e["type"] == "blob"}
    found, over = [], []
    for path, sha in blobs.items():
        m = re.fullmatch(r"requests/(.+)\.json", path)
        if not m or m[1] in seen or not ID_RE.match(m[1]):
            continue
        rid = m[1]
        try:
            reply = blobs.get(f"status/{rid}.json")
            status = gh.blob(reply) if reply else None
            if reply and not isinstance(status, dict):
                raise ValueError("status")
            if status and status.get("state") in CLOSED:
                seen.add(rid)
                over.append(rid)
                continue
            req = gh.blob(sha)
        except ValueError:
            seen.add(rid)  # 壊れた JSON は読み直しても同じ
            continue
        at = dt.datetime.now(dt.timezone.utc)
        kind = should_emit(req, None if rid in replying else status, first, at) if valid_request(rid, req) else None
        if kind:
            found.append((kind, req))
        else:
            seen.add(rid)
            if valid_request(rid, req) and expired(req, at):
                over.append(rid)
    for kind, req in sorted(found, key=lambda f: str(f[1].get("at"))):
        # 先に受け取りを返す＝アプリは「届いた」をすぐ出せる。拾い直しでは、進んだ表示を巻き戻さない
        if kind == "REQUEST":
            replying.add(req["id"])
            gh.put(f"status/{req['id']}.json", {"v": 1, "id": req["id"], "state": "received", "at": now()},
                   f"anchor: received {req['id']}")
        seen.add(req["id"])
        replying.discard(req["id"])
        emit(f"{kind}\t" + json.dumps(req, ensure_ascii=False))
    return over


def watch(gh: GitHub) -> None:
    lock = Lock(gh.repo)
    lock.take()
    offline = False
    while True:  # スリープ明けの張り直しは、つながる前に始まる。待てば直るものでは終わらない
        try:
            st, js, _ = gh.call("GET", "")
            problem = f"GitHub {st}" if st >= 500 or st == 429 or (st == 403 and "rate limit" in str(js).lower()) else ""
        except (OSError, http.client.HTTPException, ValueError) as e:
            problem = str(e)
        if not problem:
            break
        if not offline:
            emit(f"OFFLINE\t{problem}")
            offline = True
        time.sleep(30)
        if not lock.mine():
            emit("STOPPED\t別のセッションが見張りを引き継ぎました")
            return
    if st != 200:
        die(f"{gh.repo} を読めません（{st}）。gh のログインとリポジトリ名を確かめてください。")
    if not (js.get("permissions") or {}).get("push"):
        die(f"{gh.repo} に書き込む権限がありません。")
    emit(f"READY\t{gh.repo}")
    finished = Finished(gh.repo)
    seen = finished.load()
    replying: set[str] = set()
    etag, first, failures = None, True, 0
    while lock.mine():
        try:
            st, js, new = gh.call("GET", f"git/ref/heads/{BRANCH}", etag=etag)
            if st == 200:
                finished.add(scan(gh, seen, first, replying))
                etag, first = new, False  # 読み終えてから進める
            elif st == 404:
                first = False  # まだ1件も届いていない
            elif st == 401:
                die("GitHub のログインが切れました。`gh auth login` のあと、見張りをやり直してください。")
            elif st != 304:
                raise urllib.error.URLError(f"ref {st}")
            failures = 0
        # URLError は OSError の子。途中で切れた応答は HTTPException、欠けた JSON は ValueError になる
        except (OSError, http.client.HTTPException, ValueError) as e:
            failures += 1
            if failures == 5:
                emit(f"OFFLINE\t{e}")
        time.sleep(INTERVAL if failures < 5 else 30)
    emit("STOPPED\t別のセッションが見張りを引き継ぎました")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    w = sub.add_parser("watch")
    s = sub.add_parser("status")
    s.add_argument("id")
    s.add_argument("state", choices=STATES)
    s.add_argument("--pr", type=int)
    s.add_argument("--message", default="")
    for p in (w, s):
        p.add_argument("--repo")
    a = ap.parse_args()
    gh = GitHub(a.repo or default_repo(), token())
    if a.cmd == "watch":
        try:
            watch(gh)
        except KeyboardInterrupt:
            pass
        return
    if not ID_RE.match(a.id):
        sys.exit("依頼の ID が正しくありません。")
    value = {"v": 1, "id": a.id, "state": a.state, "at": now()}
    if a.pr:
        value["pr"] = a.pr
    message = sys.stdin.read().strip() if a.message == "-" else a.message
    if message:
        value["message"] = message
    try:
        gh.put(f"status/{a.id}.json", value, f"anchor: {a.state} {a.id}")
    except (OSError, http.client.HTTPException) as e:
        sys.exit(str(e))


if __name__ == "__main__":
    main()
