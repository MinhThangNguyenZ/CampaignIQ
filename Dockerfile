FROM python:3.11-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PORT=8501
COPY dashboard/requirements.txt /app/dashboard/requirements.txt
RUN python -m pip install --no-cache-dir -r dashboard/requirements.txt \
    && useradd --create-home --uid 10001 campaign
COPY .streamlit/config.toml /app/.streamlit/config.toml
COPY dashboard/ /app/dashboard/
USER campaign
EXPOSE 8501
HEALTHCHECK --interval=20s --timeout=5s --start-period=15s --retries=3 \
    CMD python -c "import os, urllib.request; urllib.request.urlopen('http://127.0.0.1:' + os.environ['PORT'] + '/_stcore/health', timeout=3)"
CMD ["sh", "-c", "exec python -m streamlit run dashboard/app.py --server.headless true --server.address 0.0.0.0 --server.port \"$PORT\""]
