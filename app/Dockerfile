FROM python:3.13-alpine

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
    PYTHONUNBUFFERED=1

RUN mkdir -p ${HOME}/app
COPY requirements.txt ${HOME}/app

RUN apk update \
 && apk add --virtual build-deps gcc g++ python3-dev musl-dev \
 && apk add --no-cache mariadb-dev \
 && pip3 install --upgrade pip \
 && pip3 install --no-cache-dir -r ${HOME}/app/requirements.txt \
 && apk del build-deps gcc g++

USER people_circles
COPY .. ${HOME}/app/

WORKDIR ${HOME}/app/

# Запускаем Gunicorn вместо Flask (4 воркера, порт 5000)
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "4", "app:app"]