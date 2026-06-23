# STRUCTURE.md

このリポジトリのファイル構成と、各ファイルの役割をまとめたもの。
後で動作検証・修正をする際に「どこを直せばいいか」をすぐ判断できるようにするためのメモ。
方針・制約そのものは [CLAUDE.md](./CLAUDE.md) を参照(このファイルは「現状の実装がどうなっているか」専用)。

---

## 全体像

```
PDF
 │  pdf_render.py
 ▼
ページ画像(PIL.Image, バッチ単位)
 │  model.py (granite-docling-258M)
 ▼
DocTags文字列(ページごと, 生テキスト)
 │  doctags/lexer.py → doctags/parser.py (doctags/otsl.py)
 ▼
IR ノード列(document.py の Node/Table)
 │  render/html.py (render/template.py, render/math.py)
 ▼
HTML(1ファイル, UTF-8)
```

`cli.py` がこの一連の流れを束ねるエントリポイント。

**検証ステータスの凡例**
- ✅ 実装済み・モデル不要のユニットテストあり
- ⚠️ 実機の granite-docling-258M 出力を観察できておらず、**公開仕様からの仮実装**(要検証)

---

## ルート直下

| ファイル | 役割 |
|---|---|
| `CLAUDE.md` | このプロジェクトの目標・制約・アーキテクチャ方針(最上位の規約)。実装はすべてこれに従う。 |
| `README.md` | セットアップ手順・使い方・現状ステータスの要約。 |
| `STRUCTURE.md` | このファイル。ファイル単位の役割マップ。 |
| `requirements.txt` | ランタイム依存(torch, transformers, PyMuPDF, pillow, numpy)。ピン留めは緩め(`>=`)。 |
| `pyproject.toml` | パッケージ定義(`src/` レイアウト)と pytest 設定。`requires-python` は開発機の都合で `>=3.11` だが、CLAUDE.md 上の本来のターゲットは 3.12。 |
| `.gitignore` | `__pycache__`, `.pytest_cache`, `*.egg-info`, `output/` の生成物などを除外。 |
| `samples/` | 検証用 PDF(英語・日本語)を置く場所。**現状は `.gitkeep` のみで空**。実機検証のボトルネック。 |
| `output/` | 実行結果の出力先(既定)。`<pdf名>/pages/page_NNNN.doctags` のキャッシュと `<pdf名>/<pdf名>.html` が入る。**現状は `.gitkeep` のみで空**。 |

---

## `src/paper2html/`(本体パッケージ)

### `__init__.py`
空。パッケージマーカーのみ。

### `__main__.py`
`python -m paper2html` のエントリ。`cli.main()` を呼ぶだけの薄いラッパー。

### `cli.py` ✅(配線のみ。モデル呼び出し部分は未検証)
全体のオーケストレーション。

- `build_arg_parser()`: CLAUDE.md で定義された CLI 引数(`-o`, `--batch-size`, `--scale`, `--pages`, `--lang`, `--resume`)をパース。
- `parse_pages_arg()`: `"1-10"` のような文字列を 0 始まり半開区間 `(start, end)` に変換。
- `default_batch_size()`: CPU=1 / CUDA=4 の既定値ロジック。
- `process_pdf()`: 1 つの PDF に対して
  1. `pdf_render.iter_page_batches()` でページ画像をバッチ取得
  2. `--resume` 指定時は `output/<pdf名>/pages/page_NNNN.doctags` の既存キャッシュを再利用、無ければ `model.pages_to_doctags()` で推論し都度保存
  3. 各ページの DocTags を `doctags.parser.parse()` で IR ノード列に変換し連結
  4. `lang.detect_language()` で言語判定(`--lang` 指定があれば優先)
  5. `render.html.render()` で HTML 文字列を生成し `output/<pdf名>/<pdf名>.html` に UTF-8 で書き出し
- `main()`: 入力がフォルダなら中の `*.pdf` を順に `process_pdf()` へ。

**注意**: `DoclingModel()` のインスタンス化はモデルのダウンロードを伴うため、このセッションでは実行確認できていない(後述)。

### `pdf_render.py` ✅(テスト済み: `tests/test_pdf_render.py`)
PDF → ページ画像のストリーミングレンダリング。

- `iter_page_batches(pdf_path, scale, batch_size, pages)`: fitz で PDF を開き、`(page_index, PIL.Image)` のリストを `batch_size` 枚ずつ yield するジェネレータ。全ページを同時にメモリに載せない。`pages` は 0 始まり半開区間。
- `page_count(pdf_path)`: 総ページ数を返すだけのヘルパー。
- `DEFAULT_SCALE = 2.0`, `DEFAULT_BATCH_SIZE = 1` もここで定義。

### `model.py` ⚠️(未実行・未検証。huggingface.co への network access がブロックされていたため)
`ibm-granite/granite-docling-258M` のロードとバッチ推論ラッパー。

- `DoclingModel.__init__`: device(cuda/cpu)・dtype(bfloat16/float32)を自動判定し、`AutoProcessor` と画像言語モデルをロード。`_attn_implementation="sdpa"` 固定(CLAUDE.md の Windows 制約に合わせた)。
  - **実装上の補足**: `transformers` の新バージョン(5.x)では `AutoModelForVision2Seq` が削除され `AutoModelForImageTextToText` に統合されていたため、`try/except ImportError` で両対応にしている。古いバージョンと挙動が変わらないかは未検証。
- `DoclingModel.pages_to_doctags(images)`: プロンプト `"Convert this page to docling."` を画像枚数分組み立て、`processor(...)` でバッチ入力を作り、`model.generate()` で DocTags 文字列のリストを返す。停止文字列に `</doctag>` / `<|end_of_text|>` を設定。
- このファイルが書き出す**生の DocTags 文字列のフォーマット自体は未観測**。`doctags/` 配下の実装が正しいかはこの出力を見て初めて確認できる。

### `lang.py` ✅(テスト済み: `tests/test_lang.py`)
言語判定(ja/en)。

- `detect_language(text, override)`: CJK文字(ひらがな/カタカナ/漢字)の比率が `JA_RATIO_THRESHOLD=0.05` 以上なら `"ja"`、それ未満なら `"en"`。`override` が `"ja"`/`"en"` ならそれを優先。空文字は `"en"` 扱い。

### `document.py` ✅(IR定義。ロジックなしなので専用テストはなし)
DocTags パーサと HTML レンダラを疎結合にする中間表現(IR)。

- `NodeKind`: `title` / `section_header` / `paragraph` / `list_item` / `caption` / `footnote` / `code` / `formula` / `table` / `picture` / `unknown`。
- `TableCell`: `text`, `row_span`, `col_span`, `is_empty`。
- `Table`: `rows: list[list[TableCell]]`。
- `Node`: `kind`, `text`, `level`(見出しレベル), `table`(Table | None), `raw_tag`(元の DocTags タグ名。UNKNOWN ノードの可視化や otsl の未対応タグ名にも使う)。

---

## `src/paper2html/doctags/`(DocTags パーサ。⚠️ 全体が公開仕様からの仮実装・要検証)

> **重要**: このディレクトリ一式は、実際の granite-docling-258M 出力をまだ観察できていない状態で、
> IBM Docling / SmolDocling の公開ドキュメントに記載された DocTags・OTSL のタグ仕様を**根拠に仮実装**したもの。
> `samples/` に実際の PDF を置いて `python -m paper2html` を一度実行し、`output/<pdf名>/pages/*.doctags`
> に出力される生テキストを見ながら、ここを最優先で見直す。

### `lexer.py` ⚠️
DocTags 文字列をトークン列に分解する字句解析器。

- `TokenType`: `OPEN` / `CLOSE` / `TEXT`。
- `Token`: `type`, `name`(タグ名), `text`(テキスト内容)。
- `tokenize(doctags)`: 正規表現 `<(/?)([a-zA-Z_][a-zA-Z0-9_]*)>` でタグを検出し、タグ以外の区間をテキストトークンとして分解。`<loc_123>` のような座標タグも「対応する CLOSE のない OPEN トークン」としてそのまま出てくる(タグ名に数字を含む)。

**要検証ポイント**: 実際のタグの命名規則(本当に `loc_123` のような形式か、属性付きの XML 風タグではないか等)がこの正規表現で本当に拾えるか。

### `parser.py` ⚠️
トークン列を IR(`document.Node`)のリストへ変換。

- `_SIMPLE_KIND_MAP`: `title`/`text`/`paragraph`/`list_item`/`caption`/`footnote`/`code`/`formula`/`picture` → 対応する `NodeKind` への単純マッピング。
- `_SECTION_HEADER_RE`: `section_header_level_(\d+)` を見出しレベルとして抽出。
- `_SKIP_CONTAINER_TAGS`: `doctag`(ルート), `page_header`, `page_footer` は無視。
- `parse(doctags)`: `lexer.tokenize()` → `_parse_tokens()`。
- `_parse_tokens()`: タグを順に走査し、`otsl` タグなら `doctags.otsl.parse_otsl()` に委譲して表ノードを生成、既知タグなら対応する `Node` を生成、**未知タグは握りつぶさず `NodeKind.UNKNOWN` として可視化**(`raw_tag` に元タグ名を保持)。
- `_find_matching_close()`: 開始タグと同名の閉じタグを深さ管理しながら探索(入れ子対応)。
- `_collect_text()`: トークン列中の TEXT トークンだけを連結(loc タグなどは自然に無視される)。

**要検証ポイント**: `_SIMPLE_KIND_MAP` に載っていない実際のタグ名がないか(例: `page_header`/`page_footer` を本文に含めるべきケースがあるか、想定外のブロック要素タグがないか)。

### `otsl.py` ⚠️(このプロジェクトで最も不確実な部分)
OTSL(表)セル列 → 行・列・結合(rowspan/colspan)を持つグリッドへの復元。

- セルトークンの解釈(**公開仕様からの仮の解釈であり最有力の要検証対象**):
  - `fcel`/`ched`/`rhed`: 内容ありセル(`ched`=列ヘッダ, `rhed`=行ヘッダ。現状 HTML レンダラ側では区別せず同じ `<td>` で出している)
  - `ecel`: 空セル
  - `lcel`: 左のセルとの水平結合の継続
  - `ucel`: 上のセルとの垂直結合の継続
  - `xcel`: 上下左右の結合の継続(**近似実装**: 上方向の結合を優先して解釈。本来の仕様と一致するか未確認)
  - `nl`: 行区切り
- `_split_rows(tokens)`: トークン列を行ごとのセルリストに分割。`loc_*` は無視。セルトークンの直後に続く TEXT をそのセルの内容として連結。**未知のセルトークンは握りつぶさず `unsupported` セットに集める**(呼び出し元の `parser.py` が `UNKNOWN` ノードとして表面化させる)。
- `parse_otsl(tokens)`: 行ごとのセルから「結合の所有者(owner)」を計算し、`lcel`/`ucel`/`xcel` の分だけ所有セルの `col_span`/`row_span` を増やし、グリッド(`document.Table`)を組み立てて返す。

**要検証ポイント**: `xcel` の解釈、`srow`(セクション行?)など本実装で未対応にしているタグが実際に出てくるか、ヘッダセル(`ched`/`rhed`)を `<th>` として扱うべきか。

### `__init__.py`
空。パッケージマーカーのみ。

---

## `src/paper2html/render/`(IR → HTML。✅ ロジック自体はテスト済み。⚠️ 入力となる IR の正しさは上記 doctags/ に依存)

### `html.py` ✅
IR ノード列 → HTML 本文。DocTags の文法は一切知らない(疎結合の境界)。

- `render(nodes, lang)`: ノードを順に処理。`LIST_ITEM` が連続する区間は `flush_list()` でまとめて `<ul><li>...</li></ul>` に変換。最後に `render_page()`(template.py)へ本文 HTML を渡す。
- `_render_node(node)`: `NodeKind` ごとに HTML タグへマッピング(`title→h1`, `section_header→h{level+1}`(最大h6), `paragraph→p`, `caption→figcaption`, `footnote→aside.footnote`, `code→pre/code`, `formula→p.formula`(math.py 経由), `table→_render_table`, `picture→プレースホルダdiv`, `unknown→HTMLコメント`)。
- `_render_table(table)`: `Table` から `<table>` を組み立て、`row_span`/`col_span` が1より大きい場合のみ `rowspan`/`colspan` 属性を付与。
- すべてのテキストは `html.escape()` でエスケープ(XSS/構文崩れ対策)。

### `template.py` ✅
HTML 全体の骨格・CSS・MathJax 読み込みタグ。

- フォントスタック: 本文用(`_FONT_STACK`、和文ゴシック含む)と等幅用(`_MONO_FONT_STACK`)を日英両対応で定義。Web フォントは使わずシステムフォントのみ(CLAUDE.md の自己完結方針)。
- `_MATHJAX_SCRIPT`: MathJax を CDN(`cdn.jsdelivr.net`)から読み込む `<script>` タグ。**オフライン実行が必要になった場合はここを差し替える**(CLAUDE.md にも明記の既知の制約)。
- `render_page(lang, body_html)`: `<html lang="...">`、`<meta charset="utf-8">` を含む HTML ひな形に本文を埋めて返す。

### `math.py` ✅
数式(LaTeX)を MathJax 記法でラップするだけの薄いモジュール。

- `wrap_formula(latex, display=True)`: `display=True` なら `\[...\]`(ブロック)、`False` なら `\(...\)`(インライン)で包む。
- **未対応**: `document.Node` 側に「インライン数式かブロック数式か」を区別するフィールドが無いため、現状は常に `display=True` 扱い(`render/html.py` の `FORMULA` 分岐で固定呼び出し)。インライン数式が DocTags 上でどう表現されるか観察してから対応する必要がある。

### `__init__.py`
空。パッケージマーカーのみ。

---

## `tests/`(すべてモデル不要・高速・決定的)

| ファイル | 検証対象 | 備考 |
|---|---|---|
| `conftest.py` | — | `make_pdf` フィクスチャ。fitz でテキスト入りの合成 PDF を即席生成する(実物の論文 PDF は不要)。 |
| `test_pdf_render.py` | `pdf_render.py` | ページ数、バッチ分割、画像オブジェクトの妥当性、`scale` による解像度変化、`pages` 範囲指定。 |
| `test_lang.py` | `lang.py` | 日本語/英語判定、`override` の優先、空文字のデフォルト挙動。 |
| `test_doctags_parser.py` | `doctags/lexer.py` + `doctags/parser.py` + `doctags/otsl.py` | 手書きの DocTags 文字列フィクスチャを使用。title/段落、見出しレベル、連続 list_item、未知タグの可視化、OTSL の単純表・`lcel`(列結合)・`ucel`(行結合)。**ここのフィクスチャ自体が仮の仕様に基づくため、実機検証後に書き直しが必要になる可能性が高い**。 |
| `test_render_html.py` | `render/html.py` | lang 属性、HTML エスケープ、`<ul>` グルーピング、表の colspan、未知ノードのコメント化、日本語本文。 |

---

## 既知の未検証・未実装ギャップ(優先度順の目印)

1. **`doctags/` 一式が実機検証されていない**(最優先)。`samples/` に英語・日本語 PDF を1つずつ置き、HF アクセス可能な環境で `python -m paper2html samples/xxx.pdf --pages 1-1` を実行 → `output/xxx/pages/page_0001.doctags` の生テキストを確認 → `lexer.py`/`parser.py`/`otsl.py` を実データに合わせて修正、が次の最重要タスク。
2. `model.py` 自体が一度も実行できていない(`DoclingModel()` のロード、`generate()` の入出力形状、`AutoModelForImageTextToText` フォールバックの動作含む)。
3. `formula` のインライン/ブロック区別が未実装(`math.py` 参照)。
4. `picture` は常にプレースホルダ(CLAUDE.md 上も初期実装はこれで可とされている)。
5. OTSL の `ched`/`rhed`(ヘッダセル)を `<th>` にするかどうか未決定(現状は `<td>` 統一)。
6. `pyproject.toml` の `requires-python` がこの開発機(3.11)向けに緩めてある。Windows/3.12 の実機では問題なく動くはずだが未確認。
