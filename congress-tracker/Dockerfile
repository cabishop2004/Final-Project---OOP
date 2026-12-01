# Congress Stock Tracker: one image for running, testing and documenting
FROM python:3.14-slim

# make runs the project Makefile; java + graphviz are needed by PlantUML
RUN apt-get update \
    && apt-get install -y --no-install-recommends make curl graphviz \
       default-jre-headless \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# install dependencies first so Docker can cache this layer
COPY requirements.txt requirements-dev.txt ./
RUN pip install --no-cache-dir -r requirements-dev.txt

COPY . .

# run as a normal user, not as root
RUN useradd --create-home tracker && chown -R tracker /app
USER tracker

CMD ["python", "tracker.py"]
