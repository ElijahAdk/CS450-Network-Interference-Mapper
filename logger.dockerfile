FROM ubuntu:latest
RUN apt update && apt install python3 python3-mysql.connector -y && apt clean
WORKDIR /app
COPY services/logger/logger.py .
#CMD ["python3", "-u", "logger.py"]
