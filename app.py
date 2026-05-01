"""Application entry point for SysDesign Forge."""

from __future__ import annotations

import inspect

from sysdesign_forge.ai_client import AIClient
from sysdesign_forge.config import get_settings
from sysdesign_forge.repository import Repository
from sysdesign_forge.services.practice_insights_service import PracticeInsightsService
from sysdesign_forge.services.review_service import ReviewService
from sysdesign_forge.services.rubric_service import RubricService
from sysdesign_forge.services.simulator_service import SimulatorService
from sysdesign_forge.services.session_service import SessionService
from sysdesign_forge.services.summary_service import SummaryService
from sysdesign_forge.ui.gradio_app import build_app


def bootstrap() -> None:
    """Initialize runtime dependencies required at startup."""
    settings = get_settings()
    repo = Repository(settings.database_path)
    repo.init_db()


def _launch_gradio_compat(app: object, **kwargs: object) -> object:
    """Launch Gradio while tolerating version-specific kwargs."""
    launch = getattr(app, "launch", None)
    if launch is None:
        raise TypeError("app has no launch() method")
    sig = inspect.signature(launch)
    filtered = {k: v for k, v in kwargs.items() if k in sig.parameters}
    return launch(**filtered)


if __name__ == "__main__":
    bootstrap()
    settings = get_settings()
    repository = Repository(settings.database_path)
    ai_client = AIClient(settings)
    summary_service = SummaryService(repository=repository, ai_client=ai_client)
    rubric_service = RubricService(repository=repository, ai_client=ai_client)
    review_service = ReviewService(repository=repository, ai_client=ai_client)
    practice_insights_service = PracticeInsightsService(repository=repository)
    service = SessionService(
        repository=repository,
        ai_client=ai_client,
        simulator_service=SimulatorService(),
        summary_service=summary_service,
        rubric_service=rubric_service,
    )
    app = build_app(
        service,
        review_service,
        practice_insights_service=practice_insights_service,
        default_locale=settings.default_locale,
    )
    _launch_gradio_compat(app, show_api=False, pwa=True)
