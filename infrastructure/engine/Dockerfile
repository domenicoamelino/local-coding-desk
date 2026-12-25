FROM node@sha256:115c0283a4266dd3efe6c0cd3841738842d8fd66fb8b4fd2eebbaee2ff7d27b8 AS node24
FROM mcr.microsoft.com/playwright@sha256:f1e7e01021efd65dd1a2c56064be399f3e4de00fd021ac561325f2bfbb2b837a
COPY --from=node24 /usr/local/bin/node /usr/local/bin/node
ENV PLAYWRIGHT_BROWSERS_PATH=/opt/browsers HOME=/tmp/user OPENCODE_DISABLE_AUTOUPDATE=true OPENCODE_DISABLE_MODELS_FETCH=true
WORKDIR /opt/kit
COPY browser-kit/package*.json ./
RUN npm ci --no-fund --no-audit --ignore-scripts && node node_modules/playwright/cli.js install chromium --only-shell && chmod -R a+rX /opt/browsers
RUN curl -fsSL --retry 2 -o /tmp/cli.tgz https://registry.npmjs.org/@opencode/cli-linux-x64/-/cli-linux-x64-2.6.6.tgz && \
    echo "Hf7kfkEGVWB4DVRNYoVuGv6kGZXOeRmyeQQEoRJC1Y8ucGrxjlrdIg5TH8ovSnjq1v/y3PBG3lQolvMNbyVjwA==" | base64 -d | od -An -v -tx1 | tr -d ' \n' >/tmp/expected && \
    test "$(sha512sum /tmp/cli.tgz | cut -d' ' -f1)" = "$(cat /tmp/expected)" && \
    tar -xOzf /tmp/cli.tgz package/bin/opencode >/usr/local/bin/opencode && chmod 755 /usr/local/bin/opencode && rm /tmp/cli.tgz
COPY browser-kit/*.mjs browser-kit/AGENTS.md ./
COPY apps/server/runtime/*.mjs /opt/runtime/
COPY agents/developer/AGENTS.md /opt/developer.md
RUN chmod 644 /opt/kit/*.json /opt/kit/*.mjs /opt/kit/AGENTS.md /opt/runtime/*.mjs /opt/developer.md
USER 1000:1000
WORKDIR /project
CMD ["opencode","--version"]
