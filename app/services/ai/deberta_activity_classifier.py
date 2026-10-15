from app.services.ai.hf_nli_activity_classifier import HuggingFaceNliActivityClassifier


class DebertaActivityClassifier(HuggingFaceNliActivityClassifier):
    """DeBERTa-v3-small MNLI implementation of ActivityType typing."""

    MODEL_KEY = "deberta"
