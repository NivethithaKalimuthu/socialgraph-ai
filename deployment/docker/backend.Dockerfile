FROM python:3.12-slim
WORKDIR /srv
COPY backend/requirements.txt backend/
RUN pip install --no-cache-dir -r backend/requirements.txt
COPY backend backend
COPY scripts scripts
COPY datasets/sample datasets/sample
WORKDIR /srv/backend
# Retrain inside the image so artefacts match the installed library versions (synthetic data).
RUN python -m training.train_all && useradd -r app && mkdir -p var && chown -R app var
USER app
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
