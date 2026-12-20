# Stage 5 (שלב ה') Playwright E2E test runner image
FROM mcr.microsoft.com/playwright/python:v1.49.0-noble

WORKDIR /app
RUN pip install --no-cache-dir playwright==1.49.0
COPY tests/e2e/ ./tests/e2e/

CMD ["python", "tests/e2e/run_all_e2e_tests.py"]
