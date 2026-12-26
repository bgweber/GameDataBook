# Python and Rust for every example in the book: the player simulator, the
# chapters' scripts, and the engine's own tests. One image, three services in
# docker-compose.yml, all with the repository mounted at /book:
#
#   docker compose run --rm sim --installs 2000 --out lake
#   docker compose run --rm python code/ch04/churn.py lake
#   docker compose run --rm cargo test golden
#
# The first run builds the image (a few minutes: it compiles the engine into
# the match3 Python package). Pinned versions are in tools/requirements.txt.

FROM rust:1-slim-bookworm

RUN apt-get update \
 && apt-get install -y --no-install-recommends python3 python3-venv libgomp1 \
 && rm -rf /var/lib/apt/lists/*

ENV VIRTUAL_ENV=/venv \
    PATH=/venv/bin:$PATH \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    MPLBACKEND=Agg
RUN python3 -m venv /venv && pip install --no-cache-dir --upgrade pip "maturin>=1.5,<2"

COPY tools/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt

# PyTorch for Chapter 26's two-tower model, the CPU-only build (the default
# build also bundles GPU libraries, which the book never uses).
RUN pip install --no-cache-dir torch==2.16.0 --index-url https://download.pytorch.org/whl/cpu

# The engine as the match3 package. The source is copied, built, and removed;
# at run time the repository's own engine/ is mounted at /book/engine.
# The image records which engine source it was built from, so
# code/try_it.py can tell when engine/ has changed and the image needs a
# rebuild (docker compose build try).
COPY engine/ /src/engine/
COPY tools/engine_fingerprint.py /src/engine_fingerprint.py
RUN cd /src/engine/python \
 && maturin build --release --out /wheels \
 && pip install --no-cache-dir /wheels/*.whl \
 && python /src/engine_fingerprint.py /src/engine > /venv/engine.fingerprint \
 && rm -rf /src /wheels

WORKDIR /book
