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

## Why a model

The documents have no fixed shape, and checking whether one supports a claim in
another takes reading. So the text cannot be kept away from the model. The
design has to control what the model can reach and do while it reads something
hostile.

## Decisions

1. The setting is an invented bank, and the use case is a business loan.
2. The application is a web form with free text, plus uploaded documents.
3. An LLM is used only where code cannot do the job.
4. A care agent faces the applicant and a separate assistant faces the officer.
5. The assistant's authority is delegated by the loan officer using it.
6. The assistant reaches application and account data through the MCP server.
7. Email to applicants is sent by the loan web service.
8. There is one AI gateway. A cloud model would be added there.
9. Account history is the bank's own and is trusted, apart from text that payers
   typed.
10. The model runs locally on a laptop rather than through a cloud API.

## Limitations

- The design gives each agent its own model instance. This lab runs one model
  for both, so that a laptop can run a larger one. They share its request queue,
  so a flood of requests to the care agent could stall the assistant (unbounded
  consumption, LLM06).

## Threats

See the [threat model](threat-model.md).
