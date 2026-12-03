# Imagem para publicar a ferramenta (Render, Fly.io, Railway, servidor próprio...).
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    OPMER_DADOS=/dados \
    OPMER_PROXY=1 \
    PORT=8000

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY opmer ./opmer
COPY wsgi.py arquivo_dados.csv ./

# Usuário sem privilégios; /dados guarda as métricas e a pesquisa (monte um volume aqui).
RUN useradd --create-home opmer && mkdir -p /dados && chown opmer /dados
USER opmer
VOLUME ["/dados"]

EXPOSE 8000
# Um processo (os pacientes de cada sessão ficam na memória), várias threads.
CMD gunicorn --workers 1 --threads 8 --bind 0.0.0.0:${PORT} --access-logfile - wsgi:app
