---
name: now
description: Mac 版 Anchor でいま出ているカードを追いかけ、まとめを作り、「これ」への質問に答える。「Anchor と一緒に復習」「/anchor:now」で使う。Use to follow the card currently shown in Anchor for Mac.
---

# いまのカードを一緒に見る（Mac 版だけ）

Anchor の設定で「AI エージェント連携」をオンにしておく。カードのリポジトリの中で始める。

1. 出力1行ごとに通知が来る形でバックグラウンド実行する（Claude Code なら Monitor ツール）。
   ```
   python3 -u "${CLAUDE_PLUGIN_ROOT}/scripts/anchor_now.py"
   ```
2. `MAKE<TAB>{JSON}` が出たら、`path` のカードを読み、1枚の HTML「いまのカード」にまとめる。毎回同じファイルを上書きし、同じ URL に出し直す。中身は、問い・結論・覚える順の筋・使う定義・覚え方と落とし穴・関連カード・この場の Q&A。
   - `artifact` が `show` のときはまだ思い出している最中なので、答えにあたる部分はすべて折りたたむ。
3. 「この」「これ」と聞かれたら、いま出ているカードのこととして答える。答えは「いまのカード」にも足す。
4. 直してと言われたら `/anchor:fix` の §2 の決まりで直す。
5. 実況はしない。まとめたら URL とひと言だけ返す。
