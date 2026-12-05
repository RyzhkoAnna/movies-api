FROM nginx:stable-alpine

ENV API_BASE_URL="" \
    API_UPSTREAM="http://api:8000"

COPY default.conf.template /etc/nginx/templates/
COPY index.html style.css app.js /usr/share/nginx/html/

EXPOSE 80