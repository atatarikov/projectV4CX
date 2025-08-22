FROM python:3.12-alpine

#
# Create a base UID/GID and SUID/SGID which will be used by container
#
RUN addgroup -S --gid 1000 people_circles \
 && adduser -S -G people_circles -u 1000 -s /bin/bash people_circles \
 && mkdir -p /run/user/1000 \
 && chown -R people_circles /run/user/1000 /home/people_circles \
 && echo people_circles:100000:65536 | tee /etc/subuid | tee /etc/subgid

ENV HOME=/home/people_circles \
    USER=people_circles \
    XDG_RUNTIME_DIR=/run/user/1000 \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

RUN mkdir -p ${HOME}/bot
COPY requirements.txt ${HOME}/bot

RUN apk update \
 && apk add --virtual build-deps gcc g++ python3-dev musl-dev \
 && apk add --no-cache mariadb-dev \
 && pip3 install --upgrade pip \
 && pip3 install --no-cache-dir -r ${HOME}/bot/requirements.txt \
 && apk del build-deps gcc g++

USER people_circles
COPY . ${HOME}/bot/

WORKDIR ${HOME}/bot/
ENTRYPOINT ["python3", "main.py"]
