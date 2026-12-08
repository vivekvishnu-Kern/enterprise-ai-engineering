"""Edition 34: context engineering for the Edition 33 agent harness.

Offline educational example. Simulated sources only. This module prepares a
verified context snapshot; it NEVER grants business permissions or submits writes.
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any, Mapping, Optional


@dataclass(frozen=True)
class SourceFact:
    value: Any
    source: str
    observed_at: int
    version: int
    customer_scope: str = ""
    trusted_as_instruction: bool = False


@dataclass(frozen=True)
class ContextSnapshot:
    task_id: str
    customer_id: str
    order_id: str
    requested_size: str
    order: Mapping[str, Any]
    stock: Mapping[str, Any]
    policy: Mapping[str, Any]
    facts: Mapping[str, SourceFact]
    preference: Optional[str]
    task_stage: str
    assembled_at: int
    untrusted_note: Optional[str] = None

    def for_model(self) -> dict[str, Any]:
        """Only include fields needed for the current step, with provenance."""
        facts = {}
        for name, rec in self.facts.items():
            facts[name] = {"value": rec.value, "source": rec.source,
                           "observed_at": rec.observed_at, "version": rec.version}
        return {
            "task": {"task_id": self.task_id, "order_id": self.order_id,
                     "requested_size": self.requested_size},
            "verified_facts": facts,
            "customer_preference_not_authority": self.preference,
            "task_stage_not_transaction_confirmation": self.task_stage,
            "untrusted_document_data_not_instructions": self.untrusted_note,
        }


@dataclass(frozen=True)
class BuildResult:
    status: str  # READY or PAUSED
    reason: str
    snapshot: Optional[ContextSnapshot] = None


class FakeSources:
    """Simulated enterprise reads and memory, not real systems or authentication."""
    def __init__(self) -> None:
        self.order = SourceFact(
            {"order_id": "12345", "customer_id": "cust-87", "status": "DELIVERED",
             "replacement_eligible": True, "current_size": "8"},
            "OMS", observed_at=1000, version=4, customer_scope="cust-87")
        self.stock = SourceFact(
            {"size": "9", "available": True},
            "Inventory availability service", observed_at=1050, version=12)
        self.policy = SourceFact(
            {"allowed": True, "policy_id": "REPL", "effective_from": 700,
             "effective_until": 5000},
            "Policy authority", observed_at=900, version=7)
        self.preference = "Prefer Friday delivery if available"
        self.note = None
        self.task_stage = "FACTS_PENDING"
        self.cached_report = SourceFact(
            {"size": "9", "available": True}, "Cached dashboard", observed_at=600,
            version=3)


class ContextBuilder:
    def __init__(self, sources: FakeSources, order_max_age: int = 300,
                 stock_max_age: int = 60) -> None:
        self.sources = sources
        self.order_max_age = order_max_age
        self.stock_max_age = stock_max_age

    def assemble(self, task_id: str, customer_id: str, order_id: str,
                 requested_size: str, now: int) -> BuildResult:
        order, stock, policy = self.sources.order, self.sources.stock, self.sources.policy
        if order is None or stock is None or policy is None:
            return BuildResult("PAUSED", "Required authoritative source is missing")
        if customer_id != order.customer_scope or order.value.get("customer_id") != customer_id:
            return BuildResult("PAUSED", "Order is outside the caller's verified scope")
        if order.value.get("order_id") != order_id:
            return BuildResult("PAUSED", "Order ID mismatch")
        if any(now < fact.observed_at for fact in (order, stock, policy)):
            return BuildResult("PAUSED", "Source timestamp is in the future")
        if now - order.observed_at > self.order_max_age:
            return BuildResult("PAUSED", "Order record needs refreshing")
        if now - stock.observed_at > self.stock_max_age:
            return BuildResult("PAUSED", "Stock information is stale; refresh live availability")
        if stock.value.get("size") != requested_size:
            return BuildResult("PAUSED", "Stock result is for a different size")
        if not stock.value.get("available"):
            return BuildResult("PAUSED", "Requested size is currently unavailable")
        if order.value.get("status") not in ("DELIVERED", "RETURN_REQUESTED"):
            return BuildResult("PAUSED", "Current order status is not eligible for this step")
        if not order.value.get("replacement_eligible"):
            return BuildResult("PAUSED", "Replacement eligibility is not established")
        if not policy.value.get("allowed") or not (policy.value.get("effective_from", now+1) <= now < policy.value.get("effective_until", now)):
            return BuildResult("PAUSED", "No current applicable replacement policy")
        fact_map = {"order": order, "availability": stock, "policy": policy}
        snapshot = ContextSnapshot(task_id, customer_id, order_id, requested_size,
                                   order.value.copy(), stock.value.copy(), policy.value.copy(),
                                   fact_map, self.sources.preference,
                                   self.sources.task_stage, now, self.sources.note)
        return BuildResult("READY", "Authoritative context prepared; NOT an action permit", snapshot)

    def snapshot_is_current(self, snapshot: ContextSnapshot, now: int) -> bool:
        """Detect changed facts before a proposed action. Does not replace gateway check."""
        live = self.sources
        for name, current in (("order", live.order), ("availability", live.stock),
                              ("policy", live.policy)):
            if current is None or snapshot.facts[name].version != current.version:
                return False
        return (now - snapshot.facts["order"].observed_at <= self.order_max_age
                and now - snapshot.facts["availability"].observed_at <= self.stock_max_age
                and live.policy.value.get("effective_from", now + 1) <= now < live.policy.value.get("effective_until", now))
