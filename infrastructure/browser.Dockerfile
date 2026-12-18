FROM hospitality-ai-web:local
USER root
RUN ./node_modules/.bin/playwright install --with-deps chromium
CMD ["npm","run","e2e"]
