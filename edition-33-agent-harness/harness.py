"""Edition 33 educational harness reference, offline and dependency-free.

This is deliberately NOT a production policy, authentication, or commerce service.
Every tool and business system is simulated.  It demonstrates how to separate
model proposals, a bounded harness, control checks, and outcome confirmation.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, Optional, Literal
from enum import Enum


class Status(str, Enum):
    RECEIVED = 'RECEIVED'
    FACTS_READY = 'FACTS_READY'
    PROPOSED = 'PROPOSED'
    AUTHORISED = 'AUTHORISED'
    PENDING_CONFIRMATION = 'PENDING_CONFIRMATION'
    CONFIRMED = 'CONFIRMED'
    PAUSED = 'PAUSED'
    BLOCKED = 'BLOCKED'


@dataclass(frozen=True)
class Order:
    order_id: str
    customer_id: str
    current_size: str
    eligible: bool
    version: int = 1


@dataclass(frozen=True)
class Proposal:
    task_id: str
    operation_id: str
    customer_id: str
    order_id: str
    requested_size: str
    evidence_version: int
    action_type: Literal['CREATE_REPLACEMENT'] = 'CREATE_REPLACEMENT'


@dataclass(frozen=True)
class Permit:
    operation_id: str
    approved_size: str
    approved_order_id: str
    evidence_version: int
    policy_version: int
    valid_until: int


@dataclass
class Task:
    task_id: str
    operation_id: str
    status: Status = Status.RECEIVED
    events: list[str] = field(default_factory=list)
    replacement_id: Optional[str] = None
    reason: str = ''

    def move(self, status: Status, reason: str = '') -> None:
        self.status = status
        self.reason = reason
        self.events.append(f'{status.value}: {reason}')


class StubModel:
    """A deterministic substitute for an LLM; replace with a real model adapter."""

    def propose(self, task_id: str, operation_id: str,
                order: Order, requested_size: str) -> Proposal:
        return Proposal(task_id, operation_id, order.customer_id,
                        order.order_id, requested_size, order.version)


class FakeEnterpriseService:
    """Order and inventory stand-in. Never stores live data or creates real orders."""

    def __init__(self) -> None:
        self.orders: Dict[str, Order] = {
            '12345': Order('12345', 'cust-87', '8', True, 4)
        }
        self.stock = {'9': True, '10': False}
        self.operations: Dict[str, str] = {}
        self.write_calls = 0
        self.lose_response: Optional[str] = None  # 'after_commit' or 'before_commit'

    def get_order(self, order_id: str) -> Order:
        return self.orders[order_id]

    def check_stock(self, requested_size: str) -> bool:
        return self.stock.get(requested_size, False)

    def get_operation_result(self, operation_id: str) -> Optional[str]:
        return self.operations.get(operation_id)

    def _apply_replacement(self, proposal: Proposal) -> str:
        """Simulated server-side idempotency on an operation ID."""
        self.write_calls += 1
        existing = self.operations.get(proposal.operation_id)
        if existing is not None:
            return existing
        if self.lose_response == 'before_commit':
            self.lose_response = None
            raise TimeoutError('request status unknown, not committed in this simulation')
        replacement_id = f'R-{len(self.operations) + 1:04d}'
        self.operations[proposal.operation_id] = replacement_id
        if self.lose_response == 'after_commit':
            self.lose_response = None
            raise TimeoutError('request committed but confirmation lost')
        return replacement_id


class FakeGateway:
    """Illustrative independent gate. Real systems need authenticated gateway enforcement."""

    def __init__(self, backend: FakeEnterpriseService, policy_version: int = 1,
                 valid_until: int = 2_000_000_000):
        self.backend = backend
        self.policy_version = policy_version
        self.valid_until = valid_until
        self.revoked = False

    def authorise(self, proposal: Proposal, order: Order, now: int) -> Optional[Permit]:
        if (self.revoked or now >= self.valid_until or
                proposal.action_type != 'CREATE_REPLACEMENT' or
                not order.eligible or proposal.customer_id != order.customer_id or
                proposal.order_id != order.order_id or
                proposal.evidence_version != order.version or
                not self.backend.check_stock(proposal.requested_size)):
            return None
        return Permit(proposal.operation_id, proposal.requested_size,
                      proposal.order_id, order.version,
                      self.policy_version, self.valid_until)

    def execute(self, proposal: Proposal, permit: Permit, now: int) -> str:
        current = self.backend.get_order(proposal.order_id)
        # Re-evaluate at the simulated execution boundary, not just in the agent.
        if (self.revoked or now >= permit.valid_until or
                permit.policy_version != self.policy_version or
                permit.operation_id != proposal.operation_id or
                permit.approved_order_id != proposal.order_id or
                permit.approved_size != proposal.requested_size or
                permit.evidence_version != current.version):
            raise PermissionError('Execution boundary denied the action')
        return self.backend._apply_replacement(proposal)


class Harness:
    def __init__(self, backend: FakeEnterpriseService,
                 gateway: FakeGateway, model: Optional[StubModel] = None,
                 max_steps: int = 8):
        self.backend = backend
        self.gateway = gateway
        self.model = model or StubModel()
        self.max_steps = max_steps
        self.tasks: Dict[str, Task] = {}
        self.allowed_tools = {'get_order', 'check_stock', 'get_operation_result',
                              'controlled_create_replacement'}

    def run(self, task_id: str, operation_id: str, order_id: str,
            customer_id: str, requested_size: str, now: int) -> Task:
        task = self.tasks.setdefault(operation_id, Task(task_id, operation_id))
        if task.status == Status.CONFIRMED:
            return task
        if task.status == Status.PENDING_CONFIRMATION:
            self._verify(task)
            return task
        if task.status not in (Status.RECEIVED,):
            return task  # never automatically restart a blocked or paused task
        if self.max_steps < 5:
            task.move(Status.PAUSED, 'Step budget exhausted before action')
            return task

        order = self.backend.get_order(order_id)
        if order.customer_id != customer_id:
            task.move(Status.BLOCKED, 'Customer identity does not match order')
            return task
        task.move(Status.FACTS_READY, f'Order version {order.version} verified')

        if not self.backend.check_stock(requested_size):
            task.move(Status.PAUSED, 'Requested item unavailable')
            return task
        proposal = self.model.propose(task_id, operation_id, order, requested_size)
        if (proposal.operation_id != operation_id or proposal.order_id != order_id or
                proposal.customer_id != customer_id or
                proposal.requested_size != requested_size):
            task.move(Status.BLOCKED, 'Malformed or changed model proposal')
            return task
        task.move(Status.PROPOSED, 'Structured action proposed')

        permit = self.gateway.authorise(proposal, order, now)
        if permit is None:
            task.move(Status.BLOCKED, 'Independent policy check denied')
            return task
        task.move(Status.AUTHORISED, 'Short-lived, action-specific permit')
        try:
            task.replacement_id = self.gateway.execute(proposal, permit, now)
            task.move(Status.PENDING_CONFIRMATION, 'Submitted; verify system outcome')
        except TimeoutError:
            task.move(Status.PENDING_CONFIRMATION, 'Unknown outcome; do not retry write')
        except PermissionError as exc:
            task.move(Status.BLOCKED, str(exc))
            return task

        self._verify(task)
        return task

    def _verify(self, task: Task) -> None:
        replacement_id = self.backend.get_operation_result(task.operation_id)
        if replacement_id is None:
            task.move(Status.PAUSED, 'Authoritative result unavailable; human review')
        else:
            task.replacement_id = replacement_id
            task.move(Status.CONFIRMED, f'Business service confirms {replacement_id}')
