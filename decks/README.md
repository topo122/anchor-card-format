# decks/ : そのまま使えるカード

自分のカードの置き場（vault）にフォルダごとコピーすると、すぐに復習を始められます。
`examples/` は書式の見本、ここは覚えるためのカードです。書式のルールは [`SPEC.md`](../SPEC.md) だけにあります。

Ready-made cards in Japanese. Copy a folder into your vault. The rules are in [`SPEC.md`](../SPEC.md).

| フォルダ | デッキ | 枚数 | 中身 |
|---|---|---|---|
| `english-words/verbs/` | 英単語/動詞 | 111 | 例文の中での意味を答える。基本の語の、つまずきやすい意味が中心 |
| `english-words/nouns/` | 英単語/名詞 | 76 | 同じ |
| `english-words/adjectives/` | 英単語/形容詞 | 58 | 同じ |
| `statistics/terms/` | 統計/用語 | 4 | 出題されない定義（`ask: false`）。ほかのカードの裏に差し込まれる |
| `statistics/descriptive/` | 統計/記述 | 14 | 平均・ばらつき・グラフ |
| `statistics/probability/` | 統計/確率 | 10 | 独立・条件つき確率・期待値 |
| `statistics/distributions/` | 統計/分布 | 11 | 二項・ポアソン・正規・t |
| `statistics/estimation/` | 統計/推定 | 9 | 標準誤差・信頼区間・偏り |
| `statistics/testing/` | 統計/検定 | 12 | p値・検出力・よくある誤り |
| `statistics/regression/` | 統計/相関と回帰 | 9 | 相関と因果・回帰の読み方 |
| `statistics/experiments/` | 統計/実験 | 8 | 比べ方・調べ方の落とし穴 |

## 使い方

```bash
cp -R anchor-card-format/decks/english-words <自分の vault>/
node anchor-card-format/lint/anchor-lint.mjs <自分の vault>
```

- 統計は `terms/` も一緒にコピーしてください。無いと差し込みが「参照先が見つかりません」になります。
- コピーしたあとは自分のカードです。直しても消してもかまいません。ただし `id` は変えないでください（学習の記録と結ぶ鍵です）。
- あとで新しい版をコピーし直しても、`id` が同じなので学習の記録は続きます。自分で直した所は上書きされます。
- 無料版で新しく始められるカードは1日5枚です。

## 出どころ

例文・訳・説明・数値例は、このリポジトリのために書き下ろしたものです。辞書・単語集・教科書・過去問の文は使っていません。
下書きには AI を使い、統計の数値は計算し直して確かめました。誤りを見つけたら [Issue](https://github.com/topo122/anchor-card-format/issues) で教えてください。

ライセンスは MIT です（[`LICENSE`](../LICENSE)）。
