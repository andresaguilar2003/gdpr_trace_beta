"""Activity typing with a compact Hugging Face NLI model."""

import json

from app.models.user_right_type import UserRightType
from app.services.ai.hf_zero_shot_client import HuggingFaceZeroShotClient
from app.specifications.activity_types import ActivityType


class HuggingFaceNliActivityClassifier:
    """Closed-vocabulary ActivityType classifier shared by model families."""

    MODEL_KEY = None
    ACTIVITY_LABELS = [
        "case start",
        "data collection",
        "data access",
        "data processing",
        "automated decision",
        "data transfer",
        "storage management",
        "user right request",
        "data deletion",
        "GDPR compliance",
        "case end",
        "other",
    ]
    ACTIVITY_MAP = {
        "case start": ActivityType.CASE_START,
        "data collection": ActivityType.DATA_COLLECTION,
        "data access": ActivityType.DATA_ACCESS,
        "data processing": ActivityType.DATA_PROCESSING,
        "automated decision": ActivityType.AUTOMATED_DECISION,
        "data transfer": ActivityType.DATA_TRANSFER,
        "storage management": ActivityType.STORAGE_MANAGEMENT,
        "user right request": ActivityType.USER_RIGHT_REQUEST,
        "data deletion": ActivityType.DATA_DELETION,
        "GDPR compliance": ActivityType.GDPR_COMPLIANCE,
        "case end": ActivityType.CASE_END,
        "other": ActivityType.OTHER,
    }
    USER_RIGHT_LABELS = [
        "access", "rectification", "erasure", "restriction", "portability",
        "objection", "automated decision review", "information", "unknown",
    ]
    USER_RIGHT_MAP = {
        "access": UserRightType.ACCESS,
        "rectification": UserRightType.RECTIFICATION,
        "erasure": UserRightType.ERASURE,
        "restriction": UserRightType.RESTRICTION,
        "portability": UserRightType.PORTABILITY,
        "objection": UserRightType.OBJECTION,
        "automated decision review": UserRightType.AUTOMATED_DECISION_REVIEW,
        "information": UserRightType.INFORMATION,
        "unknown": UserRightType.UNKNOWN,
    }

    @classmethod
    def classify(cls, activity_profiles, dataset_context=None, device="auto"):
        mapping = {}
        for profile in activity_profiles:
            name = profile.get("name")
            if not name:
                continue
            text = cls._build_activity_text(profile, dataset_context)
            activity_type = cls._classify_activity(name, text, device)
            mapping[name] = {
                "activity_type": activity_type,
                "user_right_type": (
                    cls._classify_user_right(name, text, device)
                    if activity_type == ActivityType.USER_RIGHT_REQUEST else None
                ),
            }
        return mapping

    @staticmethod
    def _build_activity_text(profile, dataset_context):
        attributes = profile.get("example_attributes", {})
        if isinstance(attributes, dict):
            attributes = list(attributes.keys())
        return (
            f"Dataset context: {dataset_context or 'unknown'}. "
            f"Activity name: {profile.get('name', '')}. "
            f"Observed attributes: {json.dumps(attributes)}."
        )

    @classmethod
    def _classify_activity(cls, name, text, device):
        heuristic = cls._heuristic_activity_type(name)
        if heuristic is not None:
            return heuristic

        candidate_labels = cls._candidate_activity_labels(name, text)
        label, _ = HuggingFaceZeroShotClient.classify(
            cls.MODEL_KEY,
            text,
            candidate_labels,
            "This activity is an example of {}.",
            device,
        )
        if label not in cls.ACTIVITY_MAP:
            raise RuntimeError(f"Unsupported ActivityType label: {label!r}")
        return cls.ACTIVITY_MAP[label]

    @classmethod
    def _candidate_activity_labels(cls, name, text):
        """Exclude semantically impossible labels before NLI score ranking.

        Compact ELECTRA checkpoints can otherwise assign generic operational
        text to rare labels such as ``user right request``. The same lexical
        affinity gate is already implicit in the RoBERTa heuristic layer.
        """
        lower_text = f"{name} {text}".lower()
        labels = list(cls.ACTIVITY_LABELS)

        right_indicators = (
            "right", "access request", "rectification", "erasure",
            "portability", "objection", "restriction",
        )
        if not any(indicator in lower_text for indicator in right_indicators):
            labels.remove("user right request")

        compliance_indicators = (
            "gdpr", "consent", "legal basis", "privacy notice",
            "compliance", "retention",
        )
        if not any(indicator in lower_text for indicator in compliance_indicators):
            labels.remove("GDPR compliance")

        return labels

    @staticmethod
    def _heuristic_activity_type(name):
        # Reuse the domain-specific deterministic mapping that constrains the
        # RoBERTa classifier before an NLI call is needed.
        from app.services.ai.roberta_activity_classifier import RobertaActivityClassifier
        return RobertaActivityClassifier._heuristic_activity_type(name)

    @classmethod
    def _classify_user_right(cls, name, text, device):
        lower_name = name.lower()
        for label, enum_value in cls.USER_RIGHT_MAP.items():
            if label != "unknown" and label in lower_name:
                return enum_value
        label, _ = HuggingFaceZeroShotClient.classify(
            cls.MODEL_KEY,
            text,
            cls.USER_RIGHT_LABELS,
            "This user rights request is about {}.",
            device,
        )
        return cls.USER_RIGHT_MAP[label]
