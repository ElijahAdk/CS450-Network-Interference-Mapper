FROM python:3.12-slim
RUN pip install --no-cache-dir mysql-connector-python docker
WORKDIR /app
COPY services/display/hmi_display.py .
CMD ["python3", "-u", "hmi_display.py"]
