FROM ubuntu:latest
RUN apt update && apt install python3 sense-hat iw iproute2 netcat-openbsd -y && apt clean
WORKDIR /app
COPY services/poller/poller.py .
CMD ["python3", "-u", "poller.py"]
