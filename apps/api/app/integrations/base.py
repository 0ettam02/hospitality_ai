from typing import Protocol, Iterable


class BaseIntegration(Protocol):
    def available(self) -> bool: ...


class PMSConnector(BaseIntegration, Protocol):
    def call(self, name: str, args) -> dict: ...


class MessagingConnector(BaseIntegration, Protocol):
    def deliver(self, reservation: str, body: str, send: bool) -> dict: ...


class CRMConnector(BaseIntegration, Protocol):
    def preferences(self, guest: str) -> dict: ...


class BrowserAutomationConnector(BaseIntegration, Protocol):
    def capture(self, authorized_page) -> Iterable[dict]: ...


class DemonstrationSource(Protocol):
    def events(self, session_id: str) -> Iterable[dict]: ...


class PlaywrightAdapter:
    """Read only explicitly instrumented PMS elements in an already authorized Page."""
    def capture(self, authorized_page):
        return authorized_page.locator("[data-pms-event]").evaluate_all(
            "(items) => items.map(e => ({action:e.dataset.pmsEvent}))"
        )
