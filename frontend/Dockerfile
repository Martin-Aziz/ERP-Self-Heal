FROM node:20-alpine

WORKDIR /app

COPY package.json package-lock.json ./
# MVP: keep container build resilient (lockfile intentionally minimal in this repo scaffold).
RUN npm install

COPY . .

EXPOSE 5173

CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0", "--port", "5173"]

