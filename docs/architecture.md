# Architecture

## System diagram

```mermaid
flowchart LR
    Applicant[Loan applicant]
    Officer[Loan officer]

    subgraph CustomerSide[Customer Services]
        CareWeb[Loan web service]
        Care[Care agent]
        CareModel[Care model]
        AppData[(Loan Application Data)]
        Mail[Mail Server]
    end

    AIG[AI gateway]

    subgraph BankSide[Internal Services]
        CaseWeb[Case web service]
        Assistant[Assistant]
        CaseModel[Assistant model]
        MCP[MCP server]
        CaseData[(Case file)]
        IdP[Identity provider]
        AccountData[(Bank Account Data)]
    end

    Applicant --> CareWeb
    CareWeb --> Care
    CareWeb --> AppData
    Care --> AIG --> CareModel
    Care --> AppData
    CareWeb-->Mail
    Mail-->Applicant

    Officer --> CaseWeb
    CaseWeb --> IdP
    Assistant-->IdP
    CaseWeb --> Assistant
    CaseWeb --> CaseData
    Assistant --> AIG --> CaseModel
    Assistant --> MCP --> AccountData
    MCP --> AppData
    CaseWeb-->AppData
    MCP --> CareWeb
```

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

See the [threat model](threat-model.md).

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
17. The model runs locally on a laptop rather than through a cloud API. The AI
    gateway is where a cloud model would be added.

## Limitations

- The design gives each agent its own model instance. This lab runs one model
  for both, so that a laptop can run a larger one. They share its request queue,
  so a flood of requests to the care agent could stall the assistant (unbounded
  consumption, LLM06).

## To revisit

Agreed for an earlier, pay stub only design, and not yet settled for this one:

- A mismatch goes back to the customer automatically.
- A score against a threshold routes to a person or to a rejection letter.
- Free text is reduced to purpose, urgency and distress before scoring.
- A credit check is compared with stated income.
