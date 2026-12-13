#!/bin/bash
# Enable / renew TLS for educore.gsi2026.com (+ www)
# Note: educore.fouane.gsi2026.com is obsolete — do not use it.
set -e
DOMAIN=educore.gsi2026.com
WWW=www.educore.gsi2026.com
WEBROOT=/home/ubuntu/tctl_shop/public
CONF=/home/ubuntu/tctl_shop/docker/nginx/nginx.conf

mkdir -p "$WEBROOT"

sudo certbot certonly --webroot -w "$WEBROOT" \
  -d "$DOMAIN" -d "$WWW" \
  --non-interactive --agree-tos -m isaac@educore.cm --expand

python3 <<'PY'
from pathlib import Path
p = Path("/home/ubuntu/tctl_shop/docker/nginx/nginx.conf")
text = p.read_text()
start = text.find("# EduCore SaaS")
if start < 0:
    raise SystemExit("educore nginx block missing")
end = text.find("# Catch-all:", start)
block = """# EduCore SaaS — educore.gsi2026.com → educore-web:80
server {
    listen 80;
    listen [::]:80;
    server_name educore.gsi2026.com www.educore.gsi2026.com;
    location /.well-known/acme-challenge/ {
        root /var/www/public;
        allow all;
    }
    location / { return 301 https://$host$request_uri; }
}
server {
    listen 443 ssl;
    listen [::]:443 ssl;
    http2 on;
    server_name educore.gsi2026.com www.educore.gsi2026.com;
    ssl_certificate /etc/letsencrypt/live/educore.gsi2026.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/educore.gsi2026.com/privkey.pem;
    ssl_protocols TLSv1.2 TLSv1.3;
    client_max_body_size 25m;
    add_header X-Frame-Options "DENY" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
    location / {
        proxy_pass http://educore-web:80;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto https;
        proxy_read_timeout 120s;
    }
}

"""
p.write_text(text[:start] + block + text[end:])
print("HTTPS block OK for educore.gsi2026.com")
PY

docker exec tctl_shop_nginx nginx -t
docker exec tctl_shop_nginx nginx -s reload
sed -i "s/^SECURE_SSL_REDIRECT=.*/SECURE_SSL_REDIRECT=True/" /home/ubuntu/educore/.env.prod
cd /home/ubuntu/educore && docker compose -p educore -f deploy/docker-compose.portainer.yml --env-file .env.prod up -d api worker
echo "TLS ready: https://$DOMAIN"
