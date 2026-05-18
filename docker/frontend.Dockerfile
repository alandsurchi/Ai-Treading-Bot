FROM node:20-alpine

WORKDIR /app

COPY frontend_web/package*.json ./
RUN npm install

COPY frontend_web ./
RUN npm run build

CMD ["npm", "run", "start"]
