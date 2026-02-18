#!/bin/sh
TITLE="${DASHBOARD_TITLE:-homelab launcher}"
PORT="${DASHBOARD_PORT:-8080}"
sed -i "s|__DASHBOARD_TITLE__|${TITLE}|g" /usr/share/nginx/html/index.html
sed -i "s|__DASHBOARD_TITLE__|${TITLE}|g" /usr/share/nginx/html/manifest.json
sed -i "s|__DASHBOARD_PORT__|${PORT}|g" /etc/nginx/conf.d/default.conf
exec nginx -g 'daemon off;'
