FROM python:3.12-slim
WORKDIR /srv
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
# One image, many deployables: "*" = monolith, or e.g. "identity" / "auth,rbac,module_registry".
ARG ENABLED_DOMAINS="*"
ENV CPO_ENABLED_DOMAINS=${ENABLED_DOMAINS}
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
