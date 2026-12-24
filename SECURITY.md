# Security Policy

## Supported version
Security fixes are currently applied to the latest deployed main-branch version.

## Reporting
Do not publish exploit details or real private data in a public issue. Contact the project owner privately through the repository owner's GitHub profile.

## Current safeguards
- Explicit consent before document processing.
- Upload extension allowlist and 5 MB limit.
- Text and public-page size limits.
- URL scheme validation, rejection of credentials, private/reserved IP filtering, and disabled redirects.
- Guest session isolation using a random HttpOnly cookie.
- API responses exclude retained full-text comparison buffers.
- Security response headers and disabled interactive API documentation.
- No arbitrary-person dossiers, face recognition, tracking, private-address discovery or location identification.

## Known limitations
- Free-hosting storage is volatile; do not treat it as durable storage.
- URL DNS checks do not pin the resolved address through the outbound connection; DNS rebinding protection needs further hardening before high-risk use.
- Rate limiting, central audit logging, external error monitoring and managed backups are not configured in this zero-cost deployment profile.
- The app is a small MVP and has not undergone an independent penetration test.

## Deployment guidance
Keep production secrets out of Git. Deploy only from a reviewed commit. Do not use this MVP for confidential or high-stakes investigations.
