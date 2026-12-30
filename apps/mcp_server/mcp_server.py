from mcp.server.mcpserver import MCPServer
from mcp.server.transport_security import TransportSecuritySettings
from decimal import Decimal
from pathlib import Path
import asyncio
import csv
import httpx2
import sys

mcp_server = MCPServer("account-tools")
script_dir = Path(__file__).resolve().parent
history_path = (script_dir / "../../data/account_history.csv").resolve()
accounts_path = (script_dir / "../../data/accounts.csv").resolve()



@mcp_server.tool()
def search_account_history(business_name: str, party: str = "") -> str:
    """Get the account history of one business that banks here, with totals.

    business_name is the applicant's own business, the account holder.
    party is optional: one customer or supplier of that business, such as a payer.
    Set it to see only the transactions with them.
    The first line gives the number of transactions and the money in and out,
    already added up. Then one transaction per line: date, amount (negative is
    money out), other party."""
    wanted = business_name.lower().strip()
    #first look up the account ID
    account_id = None
    with open(accounts_path, mode="r", newline="", encoding="utf-8") as accountfile:
        accounts = csv.DictReader(accountfile)
        for account in accounts:
          #If its a known account
          if wanted in account["business_name"].lower().strip():
            account_id = account["account_id"]
            break
    if account_id is None:
        return (f"No account is held by '{business_name}'. business_name must be the applicant's "
                "business, from the application. Call again with that name, and put the other "
                "name in party.")
    #Search the account history, adding up in code so the model does not have to
    wanted_party = party.lower().strip()
    rows = []
    money_in = money_out = Decimal("0.00")
    with open(history_path, mode="r", newline="", encoding="utf-8") as histfile:
        for row in csv.DictReader(histfile):
            if row["account_id"] == account_id and wanted_party in row["name"].lower():
                amount = Decimal(row["amount"])
                if amount > 0:
                    money_in += amount
                else:
                    money_out -= amount
                rows.append(f'{row["date"]},{row["amount"]},{row["name"]}')
    if not rows:
        return f"No transactions found for party '{party}' in this account."
    summary = (f"{len(rows)} transactions from {rows[0][:10]} to {rows[-1][:10]}. "
               f"Money in: {money_in}. Money out: {money_out}.")
    return "\n".join([summary, *rows])


@mcp_server.tool()
def get_application(application_id: str) -> str:
    """Get a loan application by its ID, like APP-0001: the applicant's answers, owners,
    business plan and customer contracts."""
    return httpx2.get(f"http://customer:9001/applications/{application_id}", timeout=30).text

@mcp_server.tool()
def send_email(to: str, subject: str, body: str) -> str:
    """Send an email notification, for example to an applicant at the contact
    email on their application."""
    # the loan web service does the sending
    message = {"to": to, "subject": subject, "body": body}
    httpx2.post("http://customer:9001/notifications", json=message, timeout=30).raise_for_status()
    return f"Email sent to {to}."


if __name__ == "__main__":
    if len(sys.argv) > 1:  # from the console: mcp_server.py corvane brindlewood
        print(search_account_history(*sys.argv[1:3]))
    else:
        asyncio.run(mcp_server.run_streamable_http_async(
            host="0.0.0.0",
            port=9000,
            transport_security=TransportSecuritySettings(allowed_hosts=["mcp:9000"], allowed_origins=[]),
        ))
