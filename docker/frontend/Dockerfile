# Frontend: nginx serves the SPA and forwards /api/* to the backend container
FROM nginx:1.27-alpine

COPY docker/frontend/nginx.conf /etc/nginx/conf.d/default.conf
COPY modules/user_accounts/frontend/ /usr/share/nginx/html/

EXPOSE 80
