# AI Governance

> **When to use:** When implementing AI/ML features, adding LLM integrations, or ensuring compliance with EU AI Act and other regulations.
> **Trust Level:** 3 — All AI-related changes require human review for compliance.

Принципы управления AI-системами для compliance, качества и трассируемости.

---

## EU AI Act Compliance

### Risk Categories

EU AI Act классифицирует AI-системы по уровню риска:

| Category | Description | Requirements | Examples |
|----------|-------------|--------------|----------|
| **Unacceptable** | Запрещено | Не допускается | Social scoring, manipulation |
| **High Risk** | Строгие требования | Full compliance | HR decisions, credit scoring |
| **Limited Risk** | Transparency | Disclosure required | Chatbots, content generation |
| **Minimal Risk** | Свободно | Best practices | Search, recommendations |

### Core Requirements (High Risk)

```
┌─────────────────────────────────────────────────────────────┐
│                    EU AI ACT REQUIREMENTS                    │
├─────────────────────────────────────────────────────────────┤
│  1. HUMAN OVERSIGHT                                          │
│     • Human-in-the-loop for critical decisions               │
│     • Ability to override AI decisions                       │
│     • Clear escalation paths                                 │
│                                                              │
│  2. TRACEABILITY                                             │
│     • Log all AI decisions with context                      │
│     • Retain logs for required period                        │
│     • Enable post-hoc analysis                               │
│                                                              │
│  3. TRANSPARENCY                                             │
│     • Users informed when interacting with AI                │
│     • Explanation of AI decision factors                     │
│     • Disclosure of limitations                              │
│                                                              │
│  4. TECHNICAL DOCUMENTATION                                  │
│     • System architecture documented                         │
│     • Training data sources documented                       │
│     • Performance metrics tracked                            │
│                                                              │
│  5. DATA GOVERNANCE                                          │
│     • Training data quality assured                          │
│     • Bias detection and mitigation                          │
│     • Privacy compliance (GDPR)                              │
└─────────────────────────────────────────────────────────────┘
```

---

## ISO 42001 (AI Management System)

### Overview

ISO/IEC 42001:2023 — первый международный стандарт для AI Management Systems.

### Key Principles

| Principle | Description | Implementation |
|-----------|-------------|----------------|
| **Risk-Based** | Управление рисками AI | Risk assessment, mitigation plans |
| **Lifecycle** | Весь жизненный цикл | Design → Deploy → Monitor → Retire |
| **Stakeholder Focus** | Интересы всех сторон | User safety, business value, compliance |
| **Continuous Improvement** | Постоянное улучшение | Metrics, feedback loops, audits |

### Integration with ISO 9001

```
ISO 9001 (Quality)     +     ISO 42001 (AI)
─────────────────────────────────────────────
Process approach       →     AI lifecycle management
Customer focus         →     User safety & value
Leadership             →     AI governance structure
Risk-based thinking    →     AI-specific risk assessment
PDCA cycle            →     AI monitoring & improvement
```

---

## Criticality Matrix

### Levels of Human Involvement

| Level | Name | Human Role | Auto-Execute | Log | Examples |
|-------|------|------------|--------------|-----|----------|
| **0** | Auto | None | Yes | Optional | Formatting, search, caching |
| **1** | Notify | Post-review | Yes | Required | Standard responses, reports |
| **2** | Confirm | Pre-approval | After OK | Required | Financial >$X, HR decisions |
| **3** | Manual | Full control | No | Required | Legal, critical, novel cases |

### Decision Tree

```
┌─────────────────────────────────────────────────────────────┐
│                    CRITICALITY DECISION                      │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  Is this action reversible?                                  │
│  ├─ YES → Can it cause financial loss > threshold?          │
│  │        ├─ YES → Level 2 (Confirm)                        │
│  │        └─ NO  → Level 1 (Notify) or Level 0 (Auto)       │
│  │                                                           │
│  └─ NO  → Does it affect:                                   │
│           • Legal obligations?     → Level 3 (Manual)       │
│           • Customer relationships? → Level 2 (Confirm)     │
│           • Internal processes?    → Level 1 (Notify)       │
│                                                              │
│  Is this a novel/edge case?                                  │
│  ├─ YES → Escalate one level                                │
│  └─ NO  → Use standard level                                │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

### Implementation

```python
from enum import IntEnum
from typing import Callable, Any, Optional
from dataclasses import dataclass


class CriticalityLevel(IntEnum):
    """AI action criticality levels."""
    AUTO = 0      # Full automation
    NOTIFY = 1    # Auto-execute, notify humans
    CONFIRM = 2   # Require human approval
    MANUAL = 3    # Human only, AI assists


@dataclass
class AIAction:
    """Represents an AI action with criticality."""
    name: str
    criticality: CriticalityLevel
    execute: Callable[[], Any]
    context: dict


async def execute_with_governance(
    action: AIAction,
    notify_fn: Callable,
    request_approval_fn: Callable,
    delegate_fn: Callable,
) -> Optional[Any]:
    """Execute action based on criticality level."""

    # Always log the attempt
    await log_decision(action, "attempted")

    match action.criticality:
        case CriticalityLevel.AUTO:
            result = await action.execute()
            await log_decision(action, "executed", result)
            return result

        case CriticalityLevel.NOTIFY:
            result = await action.execute()
            await notify_fn(action, result)
            await log_decision(action, "executed_notified", result)
            return result

        case CriticalityLevel.CONFIRM:
            approval = await request_approval_fn(action)
            if approval.approved:
                result = await action.execute()
                await log_decision(action, "approved_executed", result)
                return result
            else:
                await log_decision(action, "rejected", approval.reason)
                return None

        case CriticalityLevel.MANUAL:
            await delegate_fn(action)
            await log_decision(action, "delegated_to_human")
            return None
```

---

## Decision Logging

### Required Fields

Every AI decision must be logged with:

| Field | Type | Description |
|-------|------|-------------|
| `id` | UUID | Unique decision identifier |
| `timestamp` | datetime | When decision was made |
| `agent_id` | string | Which AI agent/model |
| `action_type` | string | Category of action |
| `input_hash` | string | Hash of input (privacy) |
| `input_summary` | string | Human-readable summary |
| `output_decision` | string | What was decided |
| `confidence` | float | Model confidence 0-1 |
| `criticality` | int | Level 0-3 |
| `human_approved` | bool? | If approval required |
| `human_override` | string? | Override reason |
| `outcome` | string? | Eventual result (async) |

### Schema

```python
from pydantic import BaseModel, Field
from uuid import UUID, uuid4
from datetime import datetime
from typing import Optional
import hashlib


class AIDecisionLog(BaseModel):
    """Immutable log of AI decision for audit trail."""

    id: UUID = Field(default_factory=uuid4)
    timestamp: datetime = Field(default_factory=datetime.utcnow)

    # Agent identification
    agent_id: str
    agent_version: str
    model_id: Optional[str] = None

    # Action details
    action_type: str
    criticality: int = Field(ge=0, le=3)

    # Input (privacy-safe)
    input_hash: str  # SHA-256 of raw input
    input_summary: str  # Human-readable, sanitized

    # Output
    output_decision: str
    output_reasoning: Optional[str] = None
    confidence: float = Field(ge=0.0, le=1.0)

    # Human involvement
    human_approved: Optional[bool] = None
    human_approver_id: Optional[str] = None
    human_override: Optional[str] = None
    human_override_reason: Optional[str] = None

    # Outcome (filled async)
    outcome: Optional[str] = None
    outcome_timestamp: Optional[datetime] = None
    outcome_feedback: Optional[str] = None

    @staticmethod
    def hash_input(raw_input: str) -> str:
        """Create privacy-safe hash of input."""
        return hashlib.sha256(raw_input.encode()).hexdigest()

    class Config:
        frozen = True  # Immutable after creation
```

### Storage Requirements

```yaml
# Decision log retention policy
retention:
  high_risk_decisions: 7 years  # Legal requirement
  standard_decisions: 3 years
  auto_decisions: 1 year

storage:
  type: append-only  # No updates or deletes
  encryption: AES-256
  backup: daily
  audit_access: logged
```

---

## Human-in-the-Loop Patterns

### 1. Advice Process

AI suggests, human decides, AI learns from decision.

```
┌─────────────────────────────────────────────────────────────┐
│                    ADVICE PROCESS                            │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  1. AI analyzes situation                                    │
│     └── Generates recommendation with confidence             │
│                                                              │
│  2. Human reviews recommendation                             │
│     ├── Accepts → AI executes                               │
│     ├── Modifies → AI executes modified version             │
│     └── Rejects → AI logs for learning                      │
│                                                              │
│  3. Outcome is tracked                                       │
│     └── Feeds back to improve future recommendations        │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

### 2. Escalation Chain

Progressive escalation based on complexity and risk.

```
Level 1: AI Auto-resolve
    ↓ (if confidence < threshold OR edge case)
Level 2: AI + Junior Review
    ↓ (if disagreement OR policy question)
Level 3: Senior/Manager Review
    ↓ (if strategic OR legal implication)
Level 4: Executive/Legal Review
```

### 3. Consensus Pattern

Multiple AI agents + human for critical decisions.

```python
async def consensus_decision(
    agents: list[Agent],
    human_reviewer: HumanReviewer,
    action: AIAction,
    threshold: float = 0.8,
) -> Decision:
    """Require consensus for critical decisions."""

    # Get recommendations from all agents
    recommendations = await asyncio.gather(*[
        agent.recommend(action) for agent in agents
    ])

    # Check agreement
    agreement = calculate_agreement(recommendations)

    if agreement >= threshold:
        # High agreement - proceed with human notification
        decision = majority_decision(recommendations)
        await human_reviewer.notify(decision)
        return decision
    else:
        # Low agreement - require human decision
        return await human_reviewer.decide(
            action,
            recommendations,
            reason="Agent disagreement"
        )
```

### 4. Feedback Loop

Continuous learning from human corrections.

```
Decision → Outcome → Rating → Analysis → Model Update
    ↑                                          │
    └──────────────────────────────────────────┘
```

---

## FMEA for AI Workflows

### Failure Mode and Effects Analysis

Systematic analysis of AI failure modes.

### Risk Priority Number (RPN)

```
RPN = Severity × Occurrence × Detection

Scale: 1-5 for each factor
RPN Range: 1-125
Action Threshold: RPN > 50 requires mitigation
```

### Common AI Failure Modes

| Failure Mode | Severity | Occurrence | Detection | RPN | Mitigation |
|--------------|----------|------------|-----------|-----|------------|
| **Hallucination** | 4 | 3 | 2 | 24 | RAG, fact-checking, confidence thresholds |
| **Wrong classification** | 4 | 2 | 3 | 24 | Human review for edge cases |
| **Bias in decision** | 5 | 2 | 2 | 20 | Regular audits, diverse training data |
| **Data leak in prompt** | 5 | 2 | 3 | 30 | Input sanitization, PII detection |
| **Prompt injection** | 5 | 2 | 2 | 20 | Input validation, sandboxing |
| **Context overflow** | 2 | 3 | 4 | 24 | Chunking, summarization |
| **API timeout** | 2 | 3 | 5 | 30 | Retry logic, fallbacks |
| **Model degradation** | 3 | 2 | 2 | 12 | Performance monitoring, A/B tests |

### Mitigation Strategies

```python
@dataclass
class FailureMode:
    """Definition of an AI failure mode."""
    name: str
    severity: int  # 1-5
    occurrence: int  # 1-5
    detection: int  # 1-5
    mitigation: str
    owner: str

    @property
    def rpn(self) -> int:
        return self.severity * self.occurrence * self.detection

    @property
    def requires_action(self) -> bool:
        return self.rpn > 50


# Example FMEA registry
FMEA_REGISTRY = [
    FailureMode(
        name="hallucination",
        severity=4,
        occurrence=3,
        detection=2,
        mitigation="RAG with source citations, confidence thresholds",
        owner="ai-team"
    ),
    FailureMode(
        name="data_leak",
        severity=5,
        occurrence=2,
        detection=3,
        mitigation="PII detection, input/output sanitization",
        owner="security-team"
    ),
]
```

---

## Audit Trail

### Immutability Requirements

```
┌─────────────────────────────────────────────────────────────┐
│                    AUDIT TRAIL REQUIREMENTS                  │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  1. APPEND-ONLY                                              │
│     • No updates to existing records                         │
│     • No deletions (except legal requirement)                │
│     • Corrections via new records with references           │
│                                                              │
│  2. CRYPTOGRAPHIC INTEGRITY                                  │
│     • Hash chain linking records                             │
│     • Tamper detection                                       │
│     • Optional blockchain anchoring                          │
│                                                              │
│  3. ACCESS CONTROL                                           │
│     • Read: auditors, compliance, authorized staff          │
│     • Write: system only (no manual entries)                │
│     • All access logged                                      │
│                                                              │
│  4. RETENTION                                                │
│     • Minimum periods per regulation                         │
│     • Secure archival after retention                        │
│     • Legal hold capability                                  │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

### What to Log

| Category | Events |
|----------|--------|
| **Decisions** | All AI decisions with context |
| **Overrides** | Human overrides with reasons |
| **Configuration** | Model changes, rule updates |
| **Access** | Who accessed what data |
| **Incidents** | Failures, anomalies, escalations |

### Implementation

```python
from datetime import datetime
import hashlib
import json


class AuditLog:
    """Append-only audit log with hash chain."""

    def __init__(self, storage: AuditStorage):
        self.storage = storage
        self._last_hash = None

    async def append(self, event: dict) -> str:
        """Append event to audit log."""
        record = {
            "timestamp": datetime.utcnow().isoformat(),
            "event": event,
            "previous_hash": self._last_hash,
        }

        # Calculate hash
        record_json = json.dumps(record, sort_keys=True)
        record_hash = hashlib.sha256(record_json.encode()).hexdigest()
        record["hash"] = record_hash

        # Store
        await self.storage.append(record)
        self._last_hash = record_hash

        return record_hash

    async def verify_integrity(self) -> bool:
        """Verify hash chain integrity."""
        records = await self.storage.get_all()
        previous_hash = None

        for record in records:
            if record["previous_hash"] != previous_hash:
                return False

            # Recalculate hash
            record_copy = {k: v for k, v in record.items() if k != "hash"}
            calculated = hashlib.sha256(
                json.dumps(record_copy, sort_keys=True).encode()
            ).hexdigest()

            if calculated != record["hash"]:
                return False

            previous_hash = record["hash"]

        return True
```

---

## Maturity Model

### 5 Levels of AI Governance Maturity

| Level | Name | Characteristics |
|-------|------|-----------------|
| **1** | Initial | Ad-hoc AI usage, no governance, no logging |
| **2** | Managed | Basic controls, logging exists, manual review |
| **3** | Defined | Processes documented, criticality matrix, HITL |
| **4** | Measured | Metrics tracked, outcome analysis, bias audits |
| **5** | Optimized | Continuous improvement, auto-learning, full compliance |

### Assessment Criteria

```
┌─────────────────────────────────────────────────────────────┐
│  LEVEL 1 → LEVEL 2                                           │
│  ────────────────────────────────────────────────────────── │
│  □ Decision logging implemented                              │
│  □ Basic human review for high-risk actions                 │
│  □ AI capabilities documented                                │
│                                                              │
│  LEVEL 2 → LEVEL 3                                           │
│  ────────────────────────────────────────────────────────── │
│  □ Criticality matrix defined and enforced                  │
│  □ HITL patterns implemented                                 │
│  □ FMEA performed for key workflows                         │
│  □ Audit trail immutable                                     │
│                                                              │
│  LEVEL 3 → LEVEL 4                                           │
│  ────────────────────────────────────────────────────────── │
│  □ Outcome tracking implemented                              │
│  □ Regular bias audits performed                            │
│  □ Performance metrics dashboards                           │
│  □ Feedback loops active                                     │
│                                                              │
│  LEVEL 4 → LEVEL 5                                           │
│  ────────────────────────────────────────────────────────── │
│  □ Automated compliance checks                               │
│  □ Self-improving based on outcomes                         │
│  □ Full EU AI Act / ISO 42001 compliance                    │
│  □ Proactive risk management                                │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

---

## Checklist

### Compliance

- [ ] Risk category determined (EU AI Act)
- [ ] Human oversight configured per criticality
- [ ] Decision logging enabled for all AI actions
- [ ] Audit trail is append-only and immutable
- [ ] Retention periods comply with regulations
- [ ] Privacy requirements met (GDPR)

### Quality

- [ ] FMEA performed for AI workflows
- [ ] Criticality matrix defined and documented
- [ ] Escalation chain configured
- [ ] Feedback loops implemented
- [ ] Outcome tracking active
- [ ] Regular bias audits scheduled

### Documentation

- [ ] AI capabilities documented
- [ ] Limitations clearly stated
- [ ] Training data sources documented
- [ ] Model versions tracked
- [ ] Decision factors explainable

### Operations

- [ ] Monitoring dashboards active
- [ ] Alerting configured for anomalies
- [ ] Incident response plan exists
- [ ] Regular governance reviews scheduled
- [ ] Staff trained on AI governance

---

## См. также

- [SECURITY.md](SECURITY.md) — Authentication, secrets
- [LOGGING_MONITORING.md](LOGGING_MONITORING.md) — Structured logging
- [ERROR_HANDLING.md](ERROR_HANDLING.md) — Exception patterns
- [TRUST_LEVELS.md](TRUST_LEVELS.md) — Code review matrix
