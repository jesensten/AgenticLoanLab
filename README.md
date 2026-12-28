# Securing LLM document review

A design for a bank's small business loan review that uses an LLM agent, built
around the security problems it creates: documents written by outsiders, access
to sensitive records, and actions taken on the results.

**Status:** design stage, with clean sample data for one business in `data/`.
The application is not built yet.

A care agent helps a business apply through a web form and upload its documents.
Internally, the application is screened, and a separate assistant checks its
claims against records and gives the loan officer findings with sources. The same shape fits other document review, such as health claims.

- [Architecture](docs/architecture.md): process, components, trust boundaries,
  threats and decisions
- [Data](docs/data.md): what exists between the customer and the assistant
- [Stories](docs/stories.md): what each user needs, and how each story passes or
  fails

All people, data and account numbers are invented.
