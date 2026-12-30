FROM python:3.12-slim@sha256:df5f432ededef71dda688441d1e57f631b2427541ac6cce5cf65da41745d3f76
RUN pip install --no-cache-dir mcp==2.4.1
RUN useradd --create-home app
WORKDIR /app
# the server finds its data at ../../data, the same as in the repo
COPY apps/mcp_server/mcp_server.py ./apps/mcp_server/
COPY data/account_history.csv data/accounts.csv ./data/
USER app
CMD ["python", "apps/mcp_server/mcp_server.py"]
