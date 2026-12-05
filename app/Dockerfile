FROM python:3.12-alpine AS build
COPY src/main.py /app/main.py
RUN python -m compileall -b /app

FROM python:3.12-alpine
ARG VERSION=0.1.0
ENV VERSION=$VERSION PYTHONUNBUFFERED=1
LABEL org.bstu.course="RSIOT" org.bstu.student.id="230242" org.bstu.variant="3" org.bstu.student.slug="230242-v3"
WORKDIR /app
COPY --from=build /app/main.pyc .
USER 10001:10001
EXPOSE 8083
HEALTHCHECK CMD ["python","-c","import urllib.request; urllib.request.urlopen('http://127.0.0.1:8083/health/live',timeout=2)"]
CMD ["python","main.pyc"]
