"""granite-docling-258M のロードとバッチ推論 (ページ画像 -> DocTags 文字列)。

モデルのロードは遅延・使い回し前提。DocTagsModel のインスタンスを保持し、
再ロードしないこと。
"""

from __future__ import annotations

from typing import Iterable

import torch
from PIL import Image
from transformers import AutoProcessor

try:
    from transformers import AutoModelForVision2Seq as _AutoModelForVisionLanguage
except ImportError:
    # transformers >= 5 では Vision2Seq が ImageTextToText に統合された
    from transformers import AutoModelForImageTextToText as _AutoModelForVisionLanguage

MODEL_ID = "ibm-granite/granite-docling-258M"
PROMPT_TEXT = "Convert this page to docling."
STOP_STRINGS = ["</doctag>", "<|end_of_text|>"]
MAX_NEW_TOKENS = 8192


class DoclingModel:
    def __init__(self) -> None:
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.dtype = torch.bfloat16 if self.device == "cuda" else torch.float32
        self.processor = AutoProcessor.from_pretrained(MODEL_ID)
        self.model = _AutoModelForVisionLanguage.from_pretrained(
            MODEL_ID,
            torch_dtype=self.dtype,
            _attn_implementation="sdpa",
        ).to(self.device)
        self.model.eval()

    def _build_prompt(self) -> str:
        messages = [
            {
                "role": "user",
                "content": [
                    {"type": "image"},
                    {"type": "text", "text": PROMPT_TEXT},
                ],
            }
        ]
        return self.processor.apply_chat_template(messages, add_generation_prompt=True)

    @torch.inference_mode()
    def pages_to_doctags(self, images: Iterable[Image.Image]) -> list[str]:
        images = list(images)
        prompts = [self._build_prompt() for _ in images]
        inputs = self.processor(
            text=prompts,
            images=[[image] for image in images],
            return_tensors="pt",
            padding=True,
        ).to(self.device)

        generated = self.model.generate(
            **inputs,
            max_new_tokens=MAX_NEW_TOKENS,
            do_sample=False,
            stop_strings=STOP_STRINGS,
            tokenizer=self.processor.tokenizer,
        )

        prompt_len = inputs["input_ids"].shape[1]
        new_tokens = generated[:, prompt_len:]
        return self.processor.batch_decode(new_tokens, skip_special_tokens=False)
