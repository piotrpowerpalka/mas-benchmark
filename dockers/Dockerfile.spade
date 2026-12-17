FROM python:3.8

WORKDIR /app
COPY . /app

RUN apt-get update && apt-get install -y tzdata  \
 && apt-get install -y --no-install-recommends netcat-openbsd curl wget ca-certificates \
 && ln -fs /usr/share/zoneinfo/Europe/Warsaw /etc/localtime \
 && dpkg-reconfigure -f noninteractive tzdata

RUN install -m 0644 /app/prosody/certs/ca.crt /usr/local/share/ca-certificates/mas-benchmark-test-ca.crt \
 && update-ca-certificates
 
RUN pip install spade

RUN chmod +x main.py
# Use environment variables passed from docker-compose

CMD python -u main.py