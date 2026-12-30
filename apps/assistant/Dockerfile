FROM python:3.12-slim@sha256:df5f432ededef71dda688441d1e57f631b2427541ac6cce5cf65da41745d3f76
RUN pip install --no-cache-dir flask==3.1.3 waitress==3.0.2 httpx==0.29.0 mcp==2.4.1
RUN useradd --create-home app && mkdir /data && chown app /data
WORKDIR /app
COPY apps/assistant/*.py ./
COPY data/corvane/registry.json data/corvane/credit_report.json ./seed/APP-0001/
COPY data/quillfield/registry.json data/quillfield/credit_report.json ./seed/APP-0002/
COPY data/coldharbor/registry.json data/coldharbor/credit_report.json ./seed/APP-0003/
USER app
CMD ["python", "web.py"]
