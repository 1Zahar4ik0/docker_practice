FROM python:3.12-slim AS build

WORKDIR /build

COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt


FROM python:3.12-slim AS runtime

WORKDIR /app

RUN useradd --create-home --uid 10001 appuser

COPY --from=build /install /usr/local
COPY app.py .

USER appuser

EXPOSE 8080

CMD ["python", "app.py"]