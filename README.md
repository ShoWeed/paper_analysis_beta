# paper2html

論文 PDF(英語・日本語)を、`ibm-granite/granite-docling-258M` の出力(DocTags)を
自前でパースして構造を保った 1 本の自己完結 HTML に変換する学習用プロジェクト。
詳しい方針・制約は [CLAUDE.md](./CLAUDE.md) を参照。

## セットアップ

```
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -r requirements.txt
pip install -e .
```

初回実行時に `ibm-granite/granite-docling-258M` を Hugging Face からダウンロードする
(数百MB〜1GB級)。キャッシュ先は既定で `%USERPROFILE%\.cache\huggingface`。
変更する場合は環境変数 `HF_HOME` を設定する。

## 使い方

```
python -m paper2html samples/example_en.pdf -o output
python -m paper2html samples/ -o output --batch-size 2 --resume
```

主なオプションは `python -m paper2html --help` を参照(CLAUDE.md にも一覧あり)。

## 開発

```
pip install pytest ruff
pytest
```

パーサ/レンダラのテストはモデルを呼ばずに実行できる(`tests/test_doctags_parser.py`,
`tests/test_render_html.py`)。`tests/test_pdf_render.py` は fitz で生成した
合成 PDF を使い、`pdf_render.py` のバッチストリーミング挙動を検証する。

## 現状のステータス

- `pdf_render.py` / `lang.py` / `document.py`(IR) / CLI 骨格: 実装・テスト済み。
- `doctags/lexer.py` / `doctags/parser.py` / `doctags/otsl.py` / `render/`:
  **実機の granite-docling-258M 出力を観察できていない仮実装**。
  IBM Docling / SmolDocling の公開仕様(DocTags, OTSL のタグ名)を根拠にしているが、
  実際のモデル出力で未検証。`samples/` に英語・日本語のサンプル PDF を置いて
  一度動かし、ダンプされた `output/<pdf名>/pages/page_*.doctags` を見ながら
  パーサを調整すること(CLAUDE.md の「観察駆動」の方針)。
