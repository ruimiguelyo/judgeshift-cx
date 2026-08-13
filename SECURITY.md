# Security Policy

JudgeShift CX is a research and portfolio project, not a production customer-support system. It
does not require application secrets or ingest live customer data.

## Reporting a vulnerability

Please use GitHub's **private vulnerability reporting** for this repository rather than opening a
public issue with exploit details. Include affected files, reproduction steps, impact, and any
suggested mitigation. I will acknowledge a complete report, assess scope, and publish a fix or
document why the behavior is out of scope.

## Supported version

Only the latest commit on the default branch is supported.

## Data and model safety

- Never add production tickets, authentication data, customer identifiers, or API keys.
- Treat prompts and candidate responses as untrusted text.
- Review upstream model and dataset licences before redistributing derivatives.
- Do not use this judge as the sole release gate or as an automated decision-maker about people.
