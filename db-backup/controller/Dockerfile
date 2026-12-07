FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY controller.py .
RUN useradd --uid 10001 --no-create-home controller
USER 10001
CMD ["python", "-u", "controller.py"]
