"""Engineering knowledge retrieval service interface and synthetic stub."""

from abc import ABC, abstractmethod
from datetime import datetime, timezone

from app.models.knowledge import (
    Citation,
    ConflictNotice,
    KnowledgeSource,
    SourceType,
)


class KnowledgeRetrievalService(ABC):
    """Contract for grounded RAG search, version awareness, and conflict detection."""

    @abstractmethod
    async def list_sources(self) -> list[KnowledgeSource]:
        """Return indexed engineering knowledge sources."""

    @abstractmethod
    async def search(
        self,
        query: str,
        *,
        top_k: int = 5,
        include_deprecated: bool = False,
    ) -> tuple[list[Citation], list[ConflictNotice]]:
        """Retrieve relevant citations and any detected source conflicts."""

    @abstractmethod
    async def health_check(self) -> tuple[bool, str]:
        """Return readiness status for pgvector / knowledge store."""


_SYNTHETIC_SOURCES: list[KnowledgeSource] = [
    KnowledgeSource(
        source_id="SRC-RB-204",
        title="HIL Test Rig Thermal Shutdown Runbook",
        source_type=SourceType.RUNBOOK,
        version="v2.4",
        updated_at=datetime(2026, 11, 12, 9, 30, tzinfo=timezone.utc),
        author="Platform Reliability Team",
        status="active",
        summary=(
            "Updated thermal cutoff threshold to 78C for Rev-C FPGA boards and "
            "requires 24V rail sequencing delay of 150ms."
        ),
    ),
    KnowledgeSource(
        source_id="SRC-WK-109",
        title="Lab Bench Power & Thermal Limits (Legacy Wiki)",
        source_type=SourceType.WIKI,
        version="v1.1",
        updated_at=datetime(2025, 4, 18, 14, 15, tzinfo=timezone.utc),
        author="Hardware Lab Ops",
        status="superseded",
        superseded_by="SRC-RB-204",
        summary=(
            "Legacy bench guide listing 85C thermal cutoff and immediate 24V power-on "
            "for Rev-A/B test fixtures."
        ),
    ),
    KnowledgeSource(
        source_id="SRC-GH-412",
        title="GitHub Issue #412: Intermittent CAN bus CRC errors under load",
        source_type=SourceType.GITHUB_ISSUE,
        version="open",
        updated_at=datetime(2026, 11, 28, 16, 45, tzinfo=timezone.utc),
        author="Firmware Team",
        status="active",
        summary=(
            "Tracks CRC drops at 1 Mbps when termination resistor jumper J4 is left open "
            "on Rack B bench harness."
        ),
    ),
]


class StubKnowledgeRetrievalService(KnowledgeRetrievalService):
    """Synthetic in-memory knowledge stub demonstrating citations and conflict flags."""

    async def list_sources(self) -> list[KnowledgeSource]:
        return list(_SYNTHETIC_SOURCES)

    async def search(
        self,
        query: str,
        *,
        top_k: int = 5,
        include_deprecated: bool = False,
    ) -> tuple[list[Citation], list[ConflictNotice]]:
        normalized = query.lower()
        citations: list[Citation] = []
        conflicts: list[ConflictNotice] = []

        if any(term in normalized for term in ("thermal", "temp", "24v", "fpga", "power", "hil")):
            citations.append(
                Citation(
                    citation_id="CIT-001",
                    source_id="SRC-RB-204",
                    title="HIL Test Rig Thermal Shutdown Runbook",
                    source_type=SourceType.RUNBOOK,
                    version="v2.4",
                    section="Section 3.2 - Rev-C Thermal Cutoff",
                    excerpt=(
                        "Set warning at 72C and hard shutdown at 78C for Rev-C FPGA "
                        "assemblies; enforce 150ms 24V sequencing delay."
                    ),
                    relevance_score=0.94,
                    updated_at=datetime(2026, 11, 12, 9, 30, tzinfo=timezone.utc),
                    is_outdated=False,
                )
            )
            if include_deprecated:
                citations.append(
                    Citation(
                        citation_id="CIT-002",
                        source_id="SRC-WK-109",
                        title="Lab Bench Power & Thermal Limits (Legacy Wiki)",
                        source_type=SourceType.WIKI,
                        version="v1.1",
                        section="Thermal Thresholds",
                        excerpt="Hard thermal shutdown configured at 85C; no 24V delay required.",
                        relevance_score=0.71,
                        updated_at=datetime(2025, 4, 18, 14, 15, tzinfo=timezone.utc),
                        is_outdated=True,
                    )
                )
            conflicts.append(
                ConflictNotice(
                    conflict_id="CONF-001",
                    topic="Rev-C Thermal Cutoff & 24V Sequencing",
                    summary=(
                        "Legacy Wiki v1.1 (SRC-WK-109) specifies 85C with no 24V delay, "
                        "conflicting with active Runbook v2.4 (SRC-RB-204) requiring 78C "
                        "and a 150ms delay."
                    ),
                    conflicting_source_ids=["SRC-RB-204", "SRC-WK-109"],
                    recommended_source_id="SRC-RB-204",
                    severity="warning",
                )
            )
        else:
            citations.append(
                Citation(
                    citation_id="CIT-003",
                    source_id="SRC-GH-412",
                    title="GitHub Issue #412: Intermittent CAN bus CRC errors under load",
                    source_type=SourceType.GITHUB_ISSUE,
                    version="open",
                    section="Bench Reproduction Notes",
                    excerpt=(
                        "Verify jumper J4 120-ohm termination on Rack B harness when "
                        "observing CRC drops above 80% bus load."
                    ),
                    relevance_score=0.82,
                    updated_at=datetime(2026, 11, 28, 16, 45, tzinfo=timezone.utc),
                    is_outdated=False,
                )
            )

        return citations[:top_k], conflicts

    async def health_check(self) -> tuple[bool, str]:
        return (
            False,
            "Knowledge retrieval is using synthetic in-memory stub data (pgvector not connected).",
        )
