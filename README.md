# Securing LLMs/Agents Lab

A design for a bank's medium-sized business loan review that uses an LLM agent,
built around the security problems it creates: documents written by outsiders,
access to sensitive records, and actions taken on the results.

**Status:** the lab runs with sample data for three businesses, and has no
controls yet. This is the baseline, tagged `baseline`.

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

- [Threat model](docs/threat-model.md): scope and diagram
- [Threats](docs/threats.csv): each threat, how it is tested and its status

`controls/` holds the settings for the agents, gateway and identity provider.
`harness/` holds the test cases.

## The design

A care agent helps a business apply through a web form and upload its documents.
Internally, a separate assistant checks the claims against records and gives the
loan officer findings with sources. The same shape fits other document review,
such as health claims.

- [Architecture](docs/architecture.md): diagram, decisions and limitations

Note: All people, data and account numbers are invented.

## Folder structure

```
docs/            Documents
apps/            The applications
  care_agent/    Loan web service, care agent, application data
  assistant/     Case web service, assistant, case file
  mcp_server/    Tools the assistant can call
controls/        Settings for the agents, gateway and identity
logs/            One JSON line per event, and sent email in outbox/; not committed
harness/         Test cases, run with promptfoo
data/            Mock data
```
