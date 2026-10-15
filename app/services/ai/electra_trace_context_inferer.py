from app.services.ai.hf_nli_trace_context_inferer import HuggingFaceNliTraceContextInferer


class ElectraTraceContextInferer(HuggingFaceNliTraceContextInferer):
    """ELECTRA-small zero-shot implementation of ProcessingContext inference."""

    MODEL_KEY = "electra"
