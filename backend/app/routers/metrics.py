from fastapi import APIRouter

from app.core.metrics import get_metrics
from app.services.llm import get_token_usage_summary

router = APIRouter(prefix="/metrics", tags=["Metrics"])


@router.get("")
def system_metrics():
    """
    System-level quality metrics (Section 5.3).

    Returns:
    - **system**: request latency p50/p95 and error rate (rolling last 1 000 requests)
    - **llm_token_usage**: cumulative token counts across all LLM calls since last restart
    - **coverage_hint**: command to compute test coverage %
    """
    return {
        "system": get_metrics(),
        "llm_token_usage": get_token_usage_summary(),
        "coverage_hint": "pytest --cov=app tests/ --cov-report=term-missing",
    }
