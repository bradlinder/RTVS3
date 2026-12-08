# audit_coverage_tests.pyi — Typing and Interface Stub for audit_coverage_tests
from __future__ import annotations
from __future__ import annotations
import sys
from pathlib import Path
from typing import Any, Dict
from diagnostic_helpers import DiagnosticItem

class _InMemorySettingsStore:

    def __init__(self, initial: Dict[str, Any] | None=...):
        ...

    def value(self, key: str, default: Any=..., type: Any=...) -> Any:
        ...

    def setValue(self, key: str, val: Any) -> None:
        ...

    def contains(self, key: str) -> bool:
        ...

    def remove(self, key: str) -> None:
        ...

class DiagnosticAuditCoverageTestsMixin:

    def _test_preferences_reset_and_static_wiring_contracts(self, item: DiagnosticItem):
        ...

    def _test_ai_benchmark_engine_and_hardware_estimation_models(self, item: DiagnosticItem):
        ...

    def _test_worker_constructors_and_dialog_launcher_contracts(self, item: DiagnosticItem):
        ...

    def _verify_wave1_p0_hotfix_regressions(self) -> None:
        ...
