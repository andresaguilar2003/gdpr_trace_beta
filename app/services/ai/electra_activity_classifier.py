from app.services.ai.hf_nli_activity_classifier import HuggingFaceNliActivityClassifier


class ElectraActivityClassifier(HuggingFaceNliActivityClassifier):
    """ELECTRA-small zero-shot implementation of ActivityType typing."""

    MODEL_KEY = "electra"
