# Edition 34 | Context Engineering Inside the Agent Harness

Part of **Engineering Enterprise AI Systems**, The Kern Lab newsletter series.

**Edition 34 article:** *Inside the Agent Harness: Engineering Context for Enterprise AI*.

This folder extends the design developed in Edition 33 with a **simulated context assembly component**. It does not replace the Edition 33 harness, gateway or transactional business services. It provides the information package that those components would consume.

## Run the offline example

Python 3.10 or newer is sufficient. No external packages, accounts, API keys or network access are needed.

```bash
cd edition-34-context-engineering
python demo.py
python integration_demo.py  # when Edition 33 is in the sibling folder
python -m unittest discover -s tests -v
```

## What the prototype demonstrates

- Source-aware context assembly using a simulated OMS, inventory service and policy authority
- Required fact checks, customer scope and example freshness limits
- A context package that keeps provenance and versions with retrieved evidence
- A distinction between customer memory and durable task state
- A check that detects changed order, stock or policy versions before a proposed action
- Failure tests for stale data, missing or expired policy, unauthorised scope and changed evidence
- An untrusted retrieved note labelled as data rather than an instruction

## How it relates to Edition 33

**Edition 33** provides the agent execution harness, a simulated independent gateway, a model adapter, task state and order submission verification.

**Edition 34** prepares the context that the harness would pass to the model. It does **not** grant permission or create orders. In a real integration, the context builder runs before model invocation. Consequential actions still pass through the independent gateway and supported enterprise APIs.

The repository should contain two sibling folders:

- `edition-33-agent-harness/`
- `edition-34-context-engineering/`

The `integration_demo.py` bridge imports the actual Edition 33 harness from the sibling folder, supplies only a verified current context, and then lets the original harness and independent simulated gateway handle the proposed action. The two additional integration tests demonstrate a confirmed action and a changed-stock refusal before a business write. The basic context demonstration can still run on its own.

## Limitations

This is an offline **educational prototype**, not production-ready software. It uses hardcoded simulated records and coarse example timestamps. It does not implement enterprise identity, real access controls, secure retrieval, a search index, a live model, durable memory, audited logging, prompt-injection protection, cryptographic permits or production gateway enforcement. Labelling retrieved text as untrusted is an illustration, not a complete security defence. Real deployments require independent controls and system-side validation.

## Technical implementation brief

[Read the Edition 34 Technical Implementation Brief (PDF)](Edition34_Technical_Implementation_Brief.pdf)

## Technical reference sources

- [OpenAI Agents SDK: Context Management](https://openai.github.io/openai-agents-python/context/)
- [OpenAI: Context Engineering and Short-Term Memory](https://developers.openai.com/cookbook/examples/agents_sdk/session_memory)
- [LangGraph: Memory](https://langchain-ai.github.io/langgraph/concepts/memory/)
- [OWASP: LLM Prompt Injection Prevention](https://cheatsheetseries.owasp.org/cheatsheets/LLM_Prompt_Injection_Prevention_Cheat_Sheet.html)
- [NIST: AI RMF Core](https://airc.nist.gov/airmf-resources/airmf/5-sec-core/)
