"""ProcessingContext inference with compact Hugging Face NLI models."""

from app.services.ai.hf_zero_shot_client import HuggingFaceZeroShotClient
from app.services.ai.roberta_trace_context_inferer import RobertaTraceContextInferer


class HuggingFaceNliTraceContextInferer(RobertaTraceContextInferer):
    """Keep RoBERTa's robust context schema and deterministic safeguards.

    The only variable component is the closed-label NLI scorer. In particular,
    keyword-based health, legal-basis, subject and retention guards remain
    identical across models, so a model failure cannot silently produce an
    ``_ERROR_`` value for every ProcessingContext field.
    """

    MODEL_KEY = None

    @classmethod
    def infer_dataset_context(cls, traces, device="auto"):
        cls._device = device
        try:
            return super().infer_dataset_context(traces)
        finally:
            cls._device = "auto"

    @classmethod
    def _classify(cls, text, labels, hypothesis_template):
        label, _ = HuggingFaceZeroShotClient.classify(
            cls.MODEL_KEY,
            text,
            labels,
            hypothesis_template,
            getattr(cls, "_device", "auto"),
        )
        return label
