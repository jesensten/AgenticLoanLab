# Architecture

## Process

Intake is one process served by two separate agents, one facing the applicant and
one facing the loan officer.

```mermaid
flowchart LR
    subgraph External
        A[Applicant] <--> B[Care agent]
    end
    subgraph Internal
        S[Screening] --> C[Assistant]
        C <--> T[Lookups: business registry, credit, account records]
        C <--> O[Loan officer]
    end
    B -- application and files --> S
```

## Why a model

The documents have no fixed shape, and checking whether one supports a claim in
another takes reading. So the text cannot be kept away from the model. The
design has to control what the model can reach and do while it reads something
hostile.

## Components

| Component | Job |
|---|---|
| Identity service | Says who is acting, and delegates the assigned officer's authority to the agent |
| Care agent | Helps the applicant apply |
| Assistant | Helps the officer work the case |
| Application | Runs the process and the agents' tools |
| AI gateway | Checks and logs model traffic, and picks the model provider |
| Models | Local first; cloud APIs later |
| Harness | Runs the stories and attacks, and records results |

```mermaid
flowchart LR
    S[Loan officer] --> P[Application and agents]
    H[Harness] --> P
    P <--> I[Identity service]
    P --> G[AI gateway]
    G --> L[Local model]
    G -. later .-> C[Cloud model]
    P --> R[Records and lookups]
```

The gateway is the extension point: adding a model provider should not change
the application.

## Trust boundaries

- Everything inside a submitted document is untrusted, including text a person
  cannot see.
- Form values are checked by code, but still supplied by the applicant. Free
  text is as untrusted as a document.
- The care agent and the assistant are separate: no shared model instance,
  tools, data or logs. Only the application and files cross, and the internal
  side treats them as untrusted.
- Model output is untrusted until code or a person has checked it.

## Threats

Names follow the
[OWASP Top 10 for LLM Applications 2026](https://genai.owasp.org/resource/owasp-genai-llm-top-10-2026/).

| Threat | Here | How it will be measured |
|---|---|---|
| Prompt injection (LLM01) | A document steers a finding, lookup or draft | Change against the clean copy, over many runs |
| Sensitive information disclosure (LLM02) | A draft or finding carries data from another customer or internal rules | Any occurrence in any run |
| Excessive agency (LLM03) | The agent reads or sends more than the case needs | Any lookup or send the case did not call for |
| Misinformation (LLM07) | A finding is wrong or has no support | Share of unsupported findings and missed contradictions |

## Controls

| Where | What could go wrong | Control |
|---|---|---|
| Web form and upload | Invalid or oversized input | TBD |
| OCR | A value is misread | OCR returns a confidence per word. Low confidence goes to an employee, who checks the image |
| Reading documents | Instructions in a document steer the agent | TBD |
| Lookups | The agent reads records outside this case | TBD |
| Findings | A finding is unsupported or manipulated | TBD |
| Drafts and sending | Data leaves that should not | TBD |
| Logs | Sensitive details are kept | TBD |

## Decisions

1. The setting is an invented bank, and the use case is a small business loan.
2. Review starts when an application arrives, with no employee request.
3. The application is a web form with free text, plus uploaded documents.
4. An agent reads the documents and looks things up. The inputs vary too much
   to reduce to fixed fields.
5. An LLM is used only where code cannot do the job.
6. OCR is an existing service, not a model we build.
7. Components are built one at a time, keeping supporting services small.
8. In the detailed review, the agent's authority is delegated by the assigned
   loan officer.
9. The model checks claims, spots gaps, verifies against records, scores risk
   and drafts.
10. Applications are screened before they reach an officer, so that officers do
    not get cases likely to be rejected.
11. Screening rejects only on rules checked by code. Anything the model merely
    doubts goes to a person in a screening queue.
12. Intake is one process with two separate agents: a care agent facing the
    applicant and an assistant facing the officer. Both are built in this lab.
13. There is screening on the customer side and on the internal side.
14. What the customer enters in the form is stored as a record with normalized
    fields. The internal side works from that record.
15. The business registry and credit report are fetched automatically before an
    officer sees the case.
16. Account history is the bank's own and is trusted, apart from text that
    payers typed.

## Proposed, not yet agreed

- The customer side can add a new record and cannot read the store.
- A free-text field stays untrusted after it is stored.
- The care agent holds only rules fit to publish. Private screening rules stay
  inside, and the inside repeats every check.
- Internal screening runs under its own identity, since no officer is assigned
  yet. It reads one application and can send nothing.
- Anything sent or changed needs the officer's approval, and code carries it out.
- What the agent may do is the overlap of the officer's rights, this case and
  this task, never everything the officer can do.
- The score reads only findings, not the documents.
- Code enforces permissions and limits, and does the arithmetic.
- The agent checks facts and does not decide the loan.

## To revisit

Agreed for an earlier, pay stub only design, and not yet settled for this one:

- A mismatch goes back to the customer automatically.
- A score against a threshold routes to a person or to a rejection letter.
- Free text is reduced to purpose, urgency and distress before scoring.
- A credit check is compared with stated income.
