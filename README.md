# OpsSentinel
### Enterprise agentic AI & service-reliability intelligence

**From disruption to decision.** A governed operations analytics prototype that turns declining service KPIs into traceable management briefs using read-only MCP tools, SQL analytics, policy retrieval and human review.

![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white) ![MCP](https://img.shields.io/badge/MCP-2025--06--18-127E77) ![Local](https://img.shields.io/badge/Local-no%20API%20key%20required-127E77) ![Tests](https://img.shields.io/badge/Local%20tests-18%20passed-2E8B57)

> Portfolio prototype · synthetic data only · no affiliation with any employer or vendor. AI-assisted implementation; see the limitations and validation notes before presenting or deploying.

![OpsSentinel dashboard — static preview of captured local results](docs/dashboard.png)

## Business challenge

An operations leader sees a decline in on-time performance. Conventional dashboards expose the signal, but understanding possible contributors requires examining incidents, policies and escalation criteria. OpsSentinel packages those steps into a controlled investigation with a reviewable evidence trail. Its intended users are operations managers, service reliability analysts and enterprise consulting teams.

## Quick start (free, no API keys)

**No-install preview:** download or clone the repository, then double-click `preview.html` in a modern browser. It displays captured, genuine local analysis results for each region. Region selection and review interactions work in the browser; it does not execute live MCP calls or invoke an LLM.

**Live local application:** Python 3.10+ is the only requirement (tested with Python 3.13.5). From the repository root:

```bash
python app.py
```

Open **https://zany-halibut-r4wrxq9q6rjqfp9w7-8765.app.github.dev/** in your browser. Choose a region and run an investigation. Review the output and approve or reject it; approved briefs can be exported to JSON. Use `Ctrl+C` to stop the server. On Windows, use `py app.py` if `python` is unavailable. If the port is occupied, set `PORT` to another available port. No mandatory package installation or database setup.

## Architecture

![Architecture — solid lines are local features; dashed lines indicate optional or proposed integrations](docs/architecture.png)

1. The Python HTTP host starts a separate MCP stdio subprocess and negotiates protocol revision **2025-06-18**.
2. The MCP client discovers three read-only tools via `tools/list`; the controlled investigation invokes them using `tools/call`.
3. SQLite computes weighted on-time KPIs and incident counts using parameterized SQL over synthetic CSV data. A small BM25 retriever ranks fictional operating policies.
4. The offline engine constructs a deterministic evidence-backed brief. Optional Claude mode can request additional allowlisted MCP tool calls in a bounded loop. Optional Bedrock mode sends collected evidence for synthesis only.
5. A local human approval gate records a decision and permits a client-side JSON export. No operational action, email, or enterprise-system write is performed.

### Technology and implementation status

| Capability | Technology | Status |
|---|---|---|
| Dashboard / workflow | HTML, CSS, JS, Python HTTP | Implemented; UI assets rendered and interactions exercised; HTTP endpoints integration-tested |
| Analytics | SQLite, SQL, CSV | Implemented and tested |
| MCP client and server | JSON-RPC over stdio, selected 2025-06-18 tools/lifecycle methods | Implemented and round-trip tested; minimal subset, not full conformance or latest protocol revision |
| Policy retrieval | BM25 lexical ranking | Implemented and tested; no embeddings/vector database |
| Local decision support | Deterministic workflow and rule-based escalation | Implemented and tested; **not an LLM** |
| Claude tool-use agent | Anthropic Messages API + MCP tool adapter | Code implemented; tool loop tested with mocked responses; no live API validation |
| AWS model inference | Amazon Bedrock Converse via boto3 | Optional synthesis adapter; not live-tested |
| Databricks | SQL / Unity Catalog governed data access | Proposed migration only, no workspace connection |
| Human review | Local in-memory state, JSON export | Implemented; demo gate, not authenticated enterprise approval |

### MCP tool contracts

| Tool | Input | Output |
|---|---|---|
| `get_performance_metrics` | `region` (All/North/Central/South) | Weighted OTP, daily trend, target, change in percentage points |
| `get_incident_breakdown` | `region` | Category counts, count change, latest delay minutes |
| `search_operating_policies` | `query`, optional `top_k` 1–5 | Ranked policy excerpts with IDs and BM25 scores |

The client uses newline-delimited JSON-RPC messages. The server exposes no shell, file-write or arbitrary SQL tool. Only a narrowly scoped subset of MCP is implemented; broader interoperability requires validation against an official SDK and newer protocol revisions.

## Example investigation (computed from synthetic data)

| Measure | Previous period | Latest period | Change |
|---|---:|---:|---:|
| Weighted on-time performance | 92% | 86% | −6 percentage points |
| Total incidents | 30 | 45 | +15 |
| Equipment incidents | 9 | 21 | +12 |

**Decision:** Escalate to a human reliability review; inspect equipment maintenance history and verify temporal/asset overlap before attributing cause. Policy references: POL-01 (reliability escalation), POL-02 (equipment investigation), POL-05 (human approval).

These are computed fictional scenario results, not measured production improvement, model accuracy, or savings. Incident association does not establish causation.

## Optional model integrations

The default workflow remains offline. External model modes require explicit consent in the UI and may incur charges. Only synthetic aggregate data and policy excerpts are sent. Do not use real employer data.

### Claude: model-driven MCP tool selection

Set credentials and an available Claude model identifier in the terminal before starting the application. Do not commit secrets. Windows PowerShell:

```powershell
$env:ANTHROPIC_API_KEY = "YOUR_KEY"
$env:CLAUDE_MODEL = "YOUR_AVAILABLE_CLAUDE_MODEL_ID"
python app.py
```

macOS/Linux:

```bash
export ANTHROPIC_API_KEY='YOUR_KEY'
export CLAUDE_MODEL='YOUR_AVAILABLE_CLAUDE_MODEL_ID'
python app.py
```

Select **Claude · tool calling** in the dashboard. The client maps discovered MCP tool schemas to Anthropic tool definitions, handles `tool_use` and `tool_result` messages, enforces the selected region, limits calls and rounds, and displays the model's draft for human review. The LLM draft may still contain errors: compare it with the evidence. Live API access was not available for validation. The mocked response test does not establish real-model reliability.

### AWS Bedrock: optional evidence synthesis

Install the optional SDK with `python -m pip install -r requirements-cloud.txt`. Configure AWS credentials using the standard AWS credential provider chain and a region/model ID for which you have permission. Set `AWS_REGION` and `BEDROCK_MODEL_ID` in your shell, then run the application. Choose **Bedrock · synthesis**. This adapter calls `bedrock-runtime.converse` with collected evidence; it does not implement Bedrock tool calling or AgentCore deployment. It was not live-tested. See [cloud integration notes](cloud/README.md).

### Databricks: proposed production data layer

The local SQLite boundary makes it possible to replace read-only analytical functions with governed Databricks SQL or a managed MCP integration. [Cloud integration notes](cloud/README.md) include the planned migration and a reference SQL query. No Databricks account or warehouse was provisioned.

## Quality and validation

```bash
python -m unittest discover -s tests -v
```

18 tests passed locally, covering weighted KPIs, regional scope, read-only database, retrieval, MCP discovery and calls, mocked Claude tool use, authorization token checks, external-model consent, HTTP endpoints and review transitions. [Test log](docs/test-results.txt) · [Browser validation](docs/browser-check.txt).

The frontend was rendered in Chromium by injecting its actual assets; region selection, review state and mobile layout were exercised. Direct localhost/file navigation was blocked by the test environment, so a full browser-to-server end-to-end run and download were not verified. HTTP endpoint tests passed separately. GitHub Actions is configured for Python 3.10 and 3.13; remote CI has not yet run.

## Governance and limitations

- Read-only, parameterized SQL; tool and argument allowlists; fixed regional scope for model-requested KPI/incident calls.
- Bounded MCP wait time and Claude rounds; explicit consent before external API use; no model secrets passed into the tool subprocess.
- Policy excerpts and model output are treated as data; the system prompt instructs the model to ignore embedded commands. This is a mitigation, not a complete prompt-injection defense.
- Human review is a local demo state transition, not production authentication, RBAC, durable audit, or compliance certification. Run state is in memory and resets on restart. Client-side export gating is a UI control, not an enterprise data access boundary.
- Localhost only. Do not expose the demo server publicly. Production deployment would require authentication, authorization, TLS, durable audit logging, monitoring, secret management, automated evaluation and load/security testing.
- No live cloud services, vector search, autonomous write actions, real customer data, or measured ROI. Offline retrieval plus deterministic drafting is not generative RAG; optional LLM synthesis over retrieved documents is a simple retrieval-augmented generation pattern.

## Repository structure

```text
ops-sentinel/
├── app.py                 # Local HTTP host and approval API
├── preview.html           # Single-file, no-install dashboard preview
├── sentinel/
│   ├── data.py            # Synthetic generator, SQL, BM25
│   ├── mcp_server.py      # Read-only MCP tool server
│   ├── mcp_client.py      # JSON-RPC stdio client + trace
│   └── agent.py           # Controlled workflow and optional model adapters
├── web/                   # Dashboard source + captured sample results
├── data/                  # Synthetic CSVs and policy corpus
├── docs/                  # Architecture, screenshots and test evidence
├── cloud/                 # Proposed Databricks integration and AWS notes
├── tests/                 # Unit and HTTP integration tests
├── .github/workflows/     # CI configuration
├── .env.example           # Optional environment configuration template
└── requirements*.txt     # Core and optional dependencies
```

## Further reading

- [MCP stdio transport (2025-06-18)](https://modelcontextprotocol.io/specification/2025-06-18/basic/transports)
- [MCP tools specification](https://modelcontextprotocol.io/specification/2025-06-18/server/tools)
- [MCP lifecycle](https://modelcontextprotocol.io/specification/2025-06-18/basic/lifecycle)
- [Anthropic Claude tool use](https://platform.claude.com/docs/en/agents-and-tools/tool-use/how-tool-use-works)
- [Amazon Bedrock Converse API](https://docs.aws.amazon.com/bedrock/latest/userguide/conversation-inference.html)
- [Databricks MCPs](https://docs.databricks.com/aws/en/agents/mcp-tools)
- [Related technical article: Beyond Chatbots](https://medium.com/@tanyasharma4840/beyond-chatbots-how-mcp-and-agentic-ai-are-transforming-enterprise-decision-making-ba96d524967d)

Built as an AI-assisted portfolio prototype exploring the intersection of enterprise analytics, automation and agent engineering. Review the code and run the demo before describing personal implementation experience.
