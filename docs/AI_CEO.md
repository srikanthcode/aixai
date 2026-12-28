# Aixphonic AI CEO — Three-Brain Executive Architecture

## Overview

The AI CEO is the founder's executive partner, not a stateless chatbot. It runs
three coordinated intelligence systems that share authorized company knowledge
while keeping independent responsibilities (spec Section 3):

| Brain | Module | Primary model chain | Responsibility |
|---|---|---|---|
| A. Founder Communication | `app/ceo/brains.py::CommunicationBrain` | GPT-6.3 Astra → DeepSeek V4.1 → … | Natural conversation, understanding, replies in founder's language |
| B. Continuous Strategic | `app/ceo/brains.py::StrategicBrain` | DeepSeek V4.1 Flash → … | Company monitoring, gap analysis, planning |
| C. Executive Execution | `app/ceo/brains.py::ExecutionBrain` | (deterministic, model-free) | Task graphs, employee delegation, approval gates |

Coordination flow for one founder instruction:

```
Founder instruction
   │
   ▼
A: understand ──► intent + language detection (deterministic, free)
   │
   ▼
C: execution gate ──► emergency stop check ──► task graph + delegation
   │
   ▼
B: strategic context ──► deterministic findings from verified snapshot
   │
   ▼
A: reply ──► records-only answer OR model reply OR honest deferred notice
   │
   ▼
Persisted to conversation store + founder preference memory
```

## Key design decisions

### 1. Deterministic first, model second
Language detection (`language.py`), intent detection (`intent.py`), status and
revenue replies, strategic gap analysis, and the entire task-delegation graph
run **without model tokens**. Models add narrative on top. This satisfies the
resource-efficiency requirement: the CEO does not burn tokens when no
meaningful work exists.

### 2. Honest deferral — never fabricate
When every model endpoint is unavailable, the gateway returns `deferred` and
the CEO replies — in the founder's own language — that the instruction is
recorded and will execute when a provider recovers. Verified revenue answers
come only from signature-verified Razorpay webhook records; pending or quoted
amounts are never reported as received.

### 3. Language parity (Tamil / English / Tanglish)
`detect_language()` classifies Unicode scripts:
- Tamil block `U+0B80–U+0BFF` only → `ta`
- Latin words only → `en`
- Both → `ta-en` (mixed)
The reply language matches what the founder just used, unless a stored
`preferred_language` preference overrides it. Clarification requests and error
notices are also localized.

### 4. Natural instructions, not commands
`detect_intent()` scores multilingual keyword tables (English + Tamil +
transliteration) and returns the dominant intent with confidence. Example:
"Research which AI products are trending today… build quickly" resolves to
`research` (most hits) even though "build" appears. Ambiguous input returns
`unknown` → the CEO asks for clarification instead of guessing.

### 5. Execution gates
- **Emergency stop** blocks task creation (423-style honest reply) but still
  answers status/revenue questions.
- Intents `build_product`, `deploy`, `customer_acquisition` create tasks marked
  `requires_approval: true` — they never auto-execute external commitments.
- Tasks form a dependency chain (`depends_on`) and are delegated round-robin
  across idle employees in the target department.

## API

| Endpoint | Purpose |
|---|---|
| `POST /v1/ceo/converse` | Full three-brain exchange: `{instruction, session_id}` → `{reply, reply_language, intent, tasks_created, brain_trace, …}` |
| `GET /v1/ceo/conversations/{session_id}` | Persistent history (survives restarts) |
| `GET /v1/ceo/strategy` | Deterministic strategic analysis of live snapshot |

## Persistence

- `aixphonic_memory.db` → `memories` table: founder preferences
  (`preferred_language`, `budget_limit`, `reporting_frequency`, …)
- `aixphonic_memory.db` → `conversations` table: full founder↔CEO history with
  language, intent, and model metadata — the founder can return days later and
  continue without repeating context.

## Testing

`tests/test_ai_ceo.py` covers: language detection (ta/en/mixed), intent
detection in both languages, task creation with dependencies, verified-record
replies, localized clarification, memory writes, emergency-stop gating,
persistent history, and deterministic strategy analysis.
