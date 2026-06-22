# CLAUDE.md

このファイルは Claude Code がこのリポジトリで作業する際の前提・規約をまとめたものです。
学習目的のプロジェクトなので、「既製の変換パイプラインに頼らず、自分の手で組み立てる」ことを最優先します。

---

## 目標

論文の PDF を、構造を保った**綺麗な HTML** に変換する。

- 入力: 論文 PDF。**英語と日本語の両方**に対応する(二段組・数式・表・図キャプションを含む)。
- 出力: 1 本の自己完結した HTML ファイル(見出し階層・段落・表・数式・脚注を反映)
- 核となるモデル: **`ibm-granite/granite-docling-258M`**(Apache-2.0, 258M, Idefics3系VLM)
- 変換の流れ: `PDF → ページ画像 → Granite-Docling 推論 → DocTags → 自作パーサ → 中間表現(IR) → 自作レンダラ → HTML`
- **長い論文でもメモリを溢れさせず、ページをバッチ処理**できること。

このプロジェクトの「学びの中心」は、**DocTags を自前でパースして HTML に落とす部分**です。
ここを既製ライブラリ(docling / docling-core 等)に任せると学習にならないため、必ず手書きします。

---

## 環境

- OS: **Windows 11**
- Python: **3.12**
- 想定 GPU: なくても動くこと(CPU フォールバック必須)。NVIDIA GPU があれば CUDA を使う。

### Windows / 3.12 固有の注意

- **ファイル出力は必ず `encoding="utf-8"` を明示する。** Windows の既定は cp932 なので、日本語や特殊記号で文字化け・例外が出る。HTML 書き出し時は特に厳守。
- `torch` の dtype: **CUDA では `bfloat16`、CPU では `float32`**(CPU で bf16 は遅い/不安定)。
- attention 実装: Windows では `flash_attention_2` は基本入らないので **`sdpa` を使う**。
- 初回実行時に HF からモデル(数百MB〜1GB級)をダウンロードする。`HF_HOME` のキャッシュ場所を README に明記。
- パスは `pathlib.Path` で扱い、`\` のハードコードを避ける。

---

## 制約(最重要)

### 使ってよいもの(代表的なライブラリ)

- `transformers` … Granite-Docling のロードと推論(`AutoProcessor` / `AutoModelForVision2Seq`)
- `torch`(必要なら `torchvision`)
- `onnx` / `onnxruntime` … ONNX 経路を試す場合は可
- `pillow` … 画像オブジェクトの取り回し
- **`PyMuPDF`(import 名は `fitz`)… PDF → ページ画像のレンダリング**(高速・高品質。インストール注意は後述)
- `numpy`
- 標準ライブラリ: `re`, `html`, `dataclasses`, `pathlib`, `argparse`, `xml.sax`/`xml.parsers` 等

### 使ってはいけないもの

- **ドキュメント変換パイプライン全般**: `docling`, `docling-core`, `marker-pdf`, `mineru`, `unstructured`, および LangChain / LlamaIndex 等のドキュメントローダ。
- とくに `docling-core` の `DocTagsDocument` / `DoclingDocument` は禁止。**DocTags → HTML は自作する**。
- 「PDF を投げたら HTML が返る」系のオールインワンも禁止。

### 自作する部分(プロジェクトの本体)

1. DocTags のトークナイザ/パーサ
2. OTSL(表)セルのグリッド復元
3. 中間表現(IR)→ HTML レンダラ
4. 数式(LaTeX)の HTML への埋め込み

### PyMuPDF (fitz) に関する注意

- `fitz` は **PyMuPDF の import 名**であり、両者は同じライブラリ。`import fitz` で使う。
- **インストールは必ず `pip install PyMuPDF`。** `pip install fitz` は無関係な別パッケージが入る罠なので絶対に使わない。
- PyMuPDF は **AGPL-3.0**。今回のような個人の学習・ローカル利用では問題ないが、将来「配布」や「ネットワークサービスとして公開」する場合は AGPL の義務(ソース開示等)が発生する点だけ留意する。
- PDF レンダラを自作するのは本筋ではないため、ラスタライズはこの代表的ライブラリに任せる(fitz は解析パイプラインではなく描画ライブラリなので制約に反しない)。

---

## アーキテクチャ

モデル出力(DocTags)と HTML を **中間表現(IR)** で疎結合にする。
パーサ(DocTags→IR)とレンダラ(IR→HTML)が独立してテストできることを設計目標とする。

```
paper2html/
├── CLAUDE.md
├── README.md
├── requirements.txt            # ピン留めした最小依存
├── src/paper2html/
│   ├── __init__.py
│   ├── cli.py                  # エントリポイント: PDF(またはフォルダ) -> HTML
│   ├── pdf_render.py           # fitz で PDF -> ページ画像を「バッチ単位で yield」
│   ├── model.py                # granite-docling のロード & バッチ推論 -> ページごとの DocTags
│   ├── lang.py                 # 言語判定(ja/en)と HTML lang 属性・フォントの決定
│   ├── document.py             # 中間表現(IR): dataclass によるノード定義
│   ├── doctags/
│   │   ├── __init__.py
│   │   ├── lexer.py            # DocTags をタグ/テキスト/座標トークンに分解
│   │   ├── parser.py           # トークン列 -> IR ツリー
│   │   └── otsl.py             # OTSL セル列 -> 表グリッド(行/列/結合)
│   └── render/
│       ├── __init__.py
│       ├── html.py             # IR -> HTML
│       ├── template.py         # HTML 骨格 + CSS(日英フォント対応)
│       └── math.py             # 数式(LaTeX) の埋め込み
├── tests/                      # パーサ/レンダラの単体テスト(モデル不要)
├── samples/                    # サンプル PDF(英語・日本語の両方)と期待 HTML
└── output/
```

### データフロー

1. `pdf_render.iter_page_batches(pdf_path, scale=2.0, batch_size=1) -> Iterator[list[(page_index, Image)]]`
   fitz でページを順次レンダリング(ズーム行列 `fitz.Matrix(scale, scale)`)。
   **全ページを一度にメモリに載せず**、`batch_size` 枚ずつ yield する(長い論文対策)。
   小さすぎると数式・添字や日本語が潰れるので `scale=2.0` 程度を既定とする。
2. `model.pages_to_doctags(images) -> list[str]`
   ページ画像のバッチ → DocTags 文字列のリスト(`<doctag>...</doctag>`)。
3. `doctags.parser.parse(doctags_str) -> list[Node]`
   ページごとの IR ノード列。
4. ページ順に IR を**逐次連結**(読み順はモデル出力の順序に従う。座標での再構成はしない)。
5. `render.html.render(nodes, lang=...) -> str` → UTF-8 で 1 ファイルに書き出し。

---

## Granite-Docling の推論メモ(transformers 単体・バッチ対応)

```python
import torch
from transformers import AutoProcessor, AutoModelForVision2Seq

DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
DTYPE  = torch.bfloat16 if DEVICE == "cuda" else torch.float32

processor = AutoProcessor.from_pretrained("ibm-granite/granite-docling-258M")
model = AutoModelForVision2Seq.from_pretrained(
    "ibm-granite/granite-docling-258M",
    torch_dtype=DTYPE,
    _attn_implementation="flash_attention_2" if DEVICE == "cuda" else "sdpa",
).to(DEVICE)

def build_prompt():
    messages = [{
        "role": "user",
        "content": [
            {"type": "image"},
            # DocTags が欲しいので "docling" 変換を指示("markdown" だと Markdown が直接返る)
            {"type": "text", "text": "Convert this page to docling."},
        ],
    }]
    return processor.apply_chat_template(messages, add_generation_prompt=True)

def pages_to_doctags(images):
    # バッチ推論: プロンプトと画像をページ数ぶん並べる
    prompts = [build_prompt() for _ in images]
    inputs = processor(
        text=prompts,
        images=[[img] for img in images],  # 1ページ=画像1枚のリスト
        return_tensors="pt",
        padding=True,
    ).to(DEVICE)

    generated = model.generate(
        **inputs,
        max_new_tokens=8192,
        do_sample=False,                 # temperature=0 相当。出力を安定させる
        stop_strings=["</doctag>", "<|end_of_text|>"],
        tokenizer=processor.tokenizer,
    )
    # 各サンプルでプロンプト長を除いてデコード -> DocTags 文字列のリストを返す
    ...
```

ポイント:

- **プロンプトは `"Convert this page to docling."`**。`"...to markdown."` にすると Markdown が返り、自作パーサの意味がなくなる。日本語ページでもプロンプトは英語のままでよい。
- 停止文字列に `</doctag>` と `<|end_of_text|>` を必ず入れる(暴走・無限ループ抑制)。
- `max_new_tokens` は 8192 程度を確保(論文ページは情報量が多い)。
- **バッチサイズの既定: CPU=1、CUDA=2〜8(VRAM に応じて)。** 258M でも高解像度ページは画像トークンが多くメモリを食うので、まず小さく始めて増やす。
- CPU 実行は遅い。動作確認は `max_new_tokens` を小さくして行う。
- 速度が欲しくなったら **ONNX / onnxruntime 経路**を検討(制約上 OK)。ただしまず transformers で正しく動かしてから。

---

## バッチ処理(長い論文 / 複数ファイル)

長い論文でも安定して通すための方針。

- **ページのストリーミング**: `pdf_render` はジェネレータで `batch_size` 枚ずつ渡す。全ページ画像を同時に保持しない。
- **逐次レンダリング**: 1 バッチ処理するごとに、その DocTags をパースして IR に変換し、ページ画像は破棄する。最後にまとめて HTML を書き出す。
- **チェックポイント / 再開**: 各ページの生 DocTags を `output/<pdf名>/pages/page_0001.doctags` に保存する。`--resume` 指定時は既存ファイルがあるページの推論をスキップ → 50 ページ級の途中でクラッシュしても無駄にしない。
- **入力はファイル or フォルダ**: フォルダを渡したら中の `*.pdf` を順に処理(複数論文のバッチ変換)。
- **進捗表示**: ページ数が多いので、現在ページ / 総ページ数を標準エラーに出す(外部の進捗バーライブラリは入れず、シンプルに)。
- **ページ範囲指定**: `--pages 1-10` で部分処理(デバッグや巨大 PDF の分割に有用)。

### CLI(想定インタフェース)

```
python -m paper2html INPUT [-o OUTPUT_DIR] [options]

INPUT                単一 PDF もしくは PDF を含むフォルダ
-o, --output-dir     出力先(既定: ./output)
--batch-size N       1バッチで推論するページ数(既定: CPU=1, CUDA=4)
--scale F            レンダリング倍率(既定: 2.0)
--pages A-B          処理するページ範囲(1始まり, 省略時は全ページ)
--lang {auto,ja,en}  HTML の言語(既定: auto = 本文から判定)
--resume             既存の page_*.doctags があれば再利用して続きから
```

---

## 多言語対応(英語 / 日本語)

- **モデルの前提**: Granite-Docling は英語が主ターゲットで、**日本語・中国語・アラビア語は experimental(早期段階)**。日本語論文では英語より精度が落ちうるので、サンプルで必ず検証し、誤認識が出やすい箇所(縦中横・ルビ・全角記号・数式中の和文)を `samples/` のメモに記録していく。
- **言語判定 (`lang.py`)**: 抽出テキスト中の CJK 文字(ひらがな/カタカナ/漢字の Unicode 範囲)の割合で `ja` / `en` を簡易判定。`--lang` 指定があれば優先。
- **HTML 出力**:
  - `<html lang="ja">` / `<html lang="en">` を判定結果で出し分ける。
  - `<meta charset="utf-8">` を必ず入れる。
  - CSS のフォントスタックを日英両対応にする(例: 本文 `"Helvetica Neue", Arial, "Hiragino Kaku Gothic ProN", "Yu Gothic", "Meiryo", sans-serif` / 等幅は和文対応のものを併記)。Web フォントは既定では使わず、システムフォントに任せる(自己完結性のため)。
- **日本語特有のケア**:
  - 日本語は分かち書きしないため、改行をそのまま連結すると不自然な空白が入りやすい。テキスト連結時、**前後が CJK 同士なら空白を入れない**正規化を入れる。
  - レンダリング倍率を上げると密な日本語の認識が改善することがある(`--scale` で調整)。
- 数式は言語に依存しないので MathJax の扱いは共通。

---

## 数式(論文なので重要)

- Granite-Docling は数式を LaTeX 系で出力する想定。`render/math.py` で扱う。
- 既定方針: **HTML テンプレートに MathJax を CDN 読み込み**し、インライン `\( ... \)` / ブロック `\[ ... \]` で埋める(実装が最小で確実)。
- オフライン要件が出たら、KaTeX のローカル同梱、または MathML 変換に切り替える(CDN を使わない選択肢を残す)。
- 数式の前後で生 LaTeX をそのまま流すと壊れることがあるので、HTML エスケープ対象から数式領域を除外する処理を入れる。

---

## DocTags の扱い

DocTags は IBM 製の構造化マークアップ。要素・座標・読み順を XML 風タグで表す。
**正式なタグ集合は「実際のモデル出力をまず観察してから」確定すること。** 推測でパーサを書かず、
`samples/` のページ(英語・日本語の両方)で生の DocTags をダンプ → そこに出たタグだけを順次サポートしていく増分開発にする。

観察時に想定される主な要素(出たものから対応する):

- ブロック要素: `<title>`, `<section_header_level_1>`(以降のレベルも), `<text>`, `<list_item>`,
  `<caption>`, `<footnote>`, `<page_header>`, `<page_footer>`, `<formula>`, `<code>`, `<picture>`
- 表: `<otsl>` の中に OTSL セルトークンが並ぶ(`<fcel>`=内容ありセル, `<ecel>`=空セル,
  行末 `<nl>`、結合系セルなど)。詳細はダンプで確認し `doctags/otsl.py` でグリッド復元。
- 座標: 各要素に `<loc_*>` 形式の正規化座標(0–500 系)が付く場合がある。
  今回は**意味的な HTML**が目的なので座標はレイアウト再構成には使わず、読み順は出力順をそのまま使う。

HTML へのマッピング指針:

| DocTags 要素 | HTML |
|---|---|
| title | `<h1>` |
| section_header_level_N | `<h{N+1}>` |
| text | `<p>` |
| list_item | `<li>`(連続するものを `<ul>`/`<ol>` でまとめる) |
| caption | `<figcaption>` |
| footnote | 末尾の脚注リスト |
| code | `<pre><code>` |
| formula | 数式として埋め込み(上記) |
| otsl 表 | `<table>`(結合は `rowspan`/`colspan`) |
| picture | プレースホルダ or 抽出画像(初期はプレースホルダで可) |

---

## 開発ワークフロー / 規約

- 言語は Python 3.12。**型ヒント必須**、IR ノードは `dataclass` で定義。
- フォーマッタ/リンタは `ruff`(開発時のみ。ランタイム依存には入れない)。
- 依存追加は勝手に行わない。新しいライブラリが必要になったら**理由を添えて相談**してから `requirements.txt` を更新する(上の制約に反する候補は提案しない)。
- 実行例: `python -m paper2html samples/example_en.pdf -o output`
- テスト: `pytest`。
  - **パーサ/レンダラはモデルを呼ばずにテストする。** 短い DocTags 文字列をフィクスチャにして IR / HTML を検証する(高速・決定的)。日本語テキストを含むケースも用意する。
  - モデル推論を含む E2E テストは `samples/`(英語・日本語)の小さい PDF で別途、低頻度で回す。
- モデルのロードは遅延(初回利用時)・使い回し(再ロードしない)。

---

## Claude Code への作業指針

1. **増分実装**: まず「1 ページの PDF → fitz でページ画像 → 生 DocTags をダンプ」までを通す。次にパーサ、次にレンダラ、最後にバッチ処理と多言語を載せる。一気に全部作らない。
2. **観察駆動**: DocTags のタグ仕様を推測で実装しない。実際の出力(英語ページと日本語ページの両方)に現れたタグから順に対応する。未知タグは握りつぶさず「未対応タグ」として可視化(ログ or HTML コメント)する。
3. **疎結合を死守**: `parser.py` は HTML を一切知らない。`html.py` は DocTags 文字列を一切知らない。間は IR のみ。
4. **禁止依存を入れない**: docling / docling-core / marker / mineru / unstructured 等を import しない。代替が必要なら自作するか相談する。
5. **メモリを溢れさせない**: 長い論文を前提に、ページはバッチでストリーミング処理し、処理済みの画像は破棄する。全ページ画像を同時に保持しない。
6. **UTF-8 厳守 / Windows パス**: 出力は `encoding="utf-8"`、パスは `pathlib`。fitz のインストールは `PyMuPDF`(`pip install fitz` は使わない)。
7. 変更後は該当範囲の `pytest` を通してから完了とする。
