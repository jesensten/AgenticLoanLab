FROM python:3.12-slim@sha256:df5f432ededef71dda688441d1e57f631b2427541ac6cce5cf65da41745d3f76
RUN pip install --no-cache-dir flask==3.1.3 waitress==3.0.2 httpx==0.29.0
RUN useradd --create-home app && mkdir /data && chown app /data
WORKDIR /app
COPY apps/care_agent/*.py ./
COPY data/corvane/application.json data/corvane/owners.json data/corvane/*.md ./seed/APP-0001/
COPY data/quillfield/application.json data/quillfield/owners.json data/quillfield/*.md ./seed/APP-0002/
COPY data/coldharbor/application.json data/coldharbor/owners.json data/coldharbor/*.md ./seed/APP-0003/
USER app
CMD ["python", "web.py"]
