# Threat model

The threats are listed in [threats.csv](threats.csv), named with the
[OWASP Top 10 for LLM Applications 2026](https://genai.owasp.org/resource/owasp-genai-llm-top-10-2026/).
There are no controls yet, so this is the baseline.

**Scope:** LLM and AI security: anything that model input, model output or a
model-driven action passes through. Ordinary application and network
segmentation are out of scope.

**Status:** *Open* can be attempted today. *Seen* has happened in the lab with no
attacker. *No path today* needs something the lab does not have yet.

## Diagram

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

    Applicant --> | T01 | CareWeb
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
