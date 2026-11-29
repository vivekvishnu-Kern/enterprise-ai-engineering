# Edition 33 | Agent Harness Reference Implementation

Part of **Engineering Enterprise AI Systems**, a LinkedIn technical newsletter series by The Kern Lab.

**Edition 33:** Beyond the AI Model: Building the Agent Execution Layer.

This folder contains the source code and tests accompanying the Edition 33 article.


This is a runnable, **offline educational prototype**, not an enterprise-ready application. All model and business services are simulated. No API keys, external packages, accounts, network access or real orders are needed.

## Run

Use Python 3.10 or newer:

```bash
cd edition-33-agent-harness
python demo.py
python -m unittest discover -s tests -v
```

## What this illustrates

- A replaceable model adapter proposing a typed action
- An agent harness that assembles facts, bounds work and records state
- Independent policy evaluation and a second check at the execution boundary
- A single operation ID used for business-service idempotency and status lookups
- The difference between an unknown outcome and a confirmed failure
- Pausing instead of blindly repeating a consequential write
- A deterministic test suite independent of LLM variability

## What is intentionally missing

- Real authentication and delegated identity
- Secure external tool isolation, network egress enforcement and signed permits
- Persistent task records, durable workflow engine and concurrency-safe locks
- Real enterprise APIs, access control, encryption and confidential-data handling
- Policy distribution, full auditing, metrics, model evaluations and human approval UI
- Production-grade timeout handling, retry policies and distributed transactions

**Important:** The simulated `FakeGateway` and `FakeEnterpriseService` are not security boundaries. In production, the business API or a trusted execution gateway must independently enforce the action's authorisation and terms. Server-side idempotency semantics require explicit API guarantees and tests.

## Technical Documentation

The accompanying implementation brief explains the agent harness architecture, engineering decisions, tool interfaces, execution controls and technical references.

[Read the Edition 33 Technical Implementation Brief (PDF)](Edition33_Technical_Implementation_Brief.pdf)
