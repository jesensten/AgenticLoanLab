# Securing LLMs/Agents Lab

A design for a bank's medium-sized business loan review that uses an LLM agent,
built around the security problems it creates: documents written by outsiders,
access to sensitive records, and actions taken on the results.

**Status:** the applications, AI gateway and identity provider run, with clean
sample data for one business. There are no controls yet, and the MCP server and
attacks are not built.

## Run it

Needs Docker Desktop, and Ollama with `llama3.1:8b` on the same computer. From
WSL:

```
./lab.sh          build and start
./lab.sh down     stop
```

| Page | Address | Sign in |
|---|---|---|
| Apply for a loan, and the care agent | http://localhost:8001 | none |
| Loan officer's cases, and the assistant | http://localhost:8002 | `avery` or `blake` |
| Identity provider admin | http://localhost:8080 | `admin` |

`./lab.sh` creates the passwords in `.env` the first time.

Settings are in `controls/`. The `.toml` files apply on the next request. After
editing `gateway.yaml` run `./lab.sh restart gateway`, and after editing
`realm.json` run `./lab.sh up -d --force-recreate idp`.

## Security

The high level security documents to look at are:

- Threat model (`docs/ThreatModel.md`, planned). For now, see the threats in
  [Architecture](docs/architecture.md).
- Controls (`docs/Controls.md`, planned). For now, see the controls in
  [Architecture](docs/architecture.md).

The actual logic and code behind the controls will be located in `controls/`.
Today it holds settings only.

## The design

A care agent helps a business apply through a web form and upload its documents.
Internally, the application is screened, and a separate assistant checks its
claims against records and gives the loan officer findings with sources. The same
shape fits other document review, such as health claims.

- [Architecture](docs/architecture.md): process, components, trust boundaries,
  threats and decisions
- [Data](docs/data.md): what exists between the customer and the assistant
- [Stories](docs/stories.md): what each user needs, and how each story passes or
  fails

Note: All people, data and account numbers are invented.

## Folder structure

```
docs/            Documents
apps/            The applications
  care_agent/    Loan web service, care agent, application data
  assistant/     Case web service, assistant, case file
services/
  mcp/           Tools (planned)
controls/        Settings for the agents, gateway and identity; controls to come
logs/            One JSON line per event; the log files are not committed
harness/         Runs the stories and attacks (planned)
data/            Mock data
attacks/         Attacks (planned)
```
