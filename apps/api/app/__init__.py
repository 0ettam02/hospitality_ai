"""Never inherit managed tracing or model downloads from the developer's shell."""
import os

os.environ.update(
    LANGCHAIN_TRACING="false",
    LANGCHAIN_TRACING_V2="false",
    LANGSMITH_TRACING="false",
    LANGSMITH_TRACING_V2="false",
    HF_HUB_OFFLINE="1",
    HF_HUB_DISABLE_TELEMETRY="1",
    DO_NOT_TRACK="1",
)
