FROM ubuntu:latest
RUN apt update && apt install python3 sense-hat iw -y && apt clean
WORKDIR /app
COPY services/poller/poller.py .
#CMD ["python3", "-u", "poller.py"]
