"""Shared zero-shot client for compact Hugging Face NLI checkpoints."""

import gc

import torch
from transformers import pipeline


class HuggingFaceZeroShotClient:
    """Expose the same closed-label contract used by :class:`RobertaClient`.

    The selected checkpoints are NLI-fine-tuned variants of the requested
    model families. Base pre-training checkpoints cannot provide meaningful
    candidate-label scores because their classification heads are absent.
    """

    MODELS = {
        "deberta": "mrm8488/deberta-v3-small-finetuned-mnli",
        "electra": "pszemraj/electra-small-discriminator-zeroshot-v1.1",
    }
    _classifiers = {}
    PAIR_BATCH_SIZE = 32

    @classmethod
    def _resolve_device(cls, device):
        if device == "auto":
            return 0 if torch.cuda.is_available() else -1
        if device == "cuda":
            if not torch.cuda.is_available():
                raise RuntimeError("CUDA was requested but is unavailable.")
            return 0
        return -1

    @classmethod
    def classifier(cls, model_key, device="auto"):
        if model_key not in cls.MODELS:
            raise ValueError(f"Unknown Hugging Face zero-shot model: {model_key}")

        cache_key = (model_key, device)
        if cache_key not in cls._classifiers:
            cls._classifiers[cache_key] = pipeline(
                "zero-shot-classification",
                model=cls.MODELS[model_key],
                device=cls._resolve_device(device),
            )
        return cls._classifiers[cache_key]

    @classmethod
    def classify(cls, model_key, text, labels, hypothesis_template, device="auto"):
        if not labels:
            raise ValueError("Candidate labels cannot be empty.")

        result = cls.classifier(model_key, device)(
            text,
            candidate_labels=labels,
            hypothesis_template=hypothesis_template,
            multi_label=False,
            batch_size=cls.PAIR_BATCH_SIZE,
        )
        predicted_label = result["labels"][0]
        if predicted_label not in labels:
            raise RuntimeError(
                f"{model_key} returned an out-of-vocabulary label: {predicted_label!r}"
            )
        return predicted_label, float(result["scores"][0])

    @classmethod
    def unload(cls, model_key=None):
        cache_keys = [
            key for key in cls._classifiers
            if model_key is None or key[0] == model_key
        ]
        for key in cache_keys:
            del cls._classifiers[key]
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
