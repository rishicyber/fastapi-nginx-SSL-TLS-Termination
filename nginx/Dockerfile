FROM nginx:alpine

RUN apk add --no-cache openssl

RUN mkdir -p /etc/nginx/certs

RUN openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
    -keyout /etc/nginx/certs/privkey.pem \
    -out /etc/nginx/certs/fullchain.pem \
    -subj "/C=IN/ST=Maharashtra/L=Mumbai/O=Learning/OU=NginxFastAPI/CN=localhost"

COPY nginx.conf /etc/nginx/nginx.conf

EXPOSE 80 443