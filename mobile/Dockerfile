# Production web server using Nginx for Flutter Web App
FROM nginx:alpine AS runner

# Copy compiled static web files
COPY build/web /usr/share/nginx/html

# Copy custom Nginx configuration
COPY nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
