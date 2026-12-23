# Network and response controls

## Outbound requests

Inventory approved destinations, including required internal integrations.
Prefer service identifiers mapped to fixed endpoints. Where URLs are required,
use a maintained parser; validate the normalized scheme, exact host and port
against policy. Reject ambiguous parsing, userinfo and unsupported schemes.

Resolve both A and AAAA records through the approved resolver. Validate every
candidate and bind connections, retries and fallback connections to validated
addresses while preserving hostname and TLS certificate checks; see [curl's connection contract](https://everything.curl.dev/usingcurl/connections/name.html).
A second unchecked DNS lookup by the client invalidates an earlier check. Public-fetch
policies must exclude loopback, private, link-local, multicast, reserved and
metadata destinations; scope required internal access to named services and
their approved networks.

Disable automatic redirects. If an integration requires them, bound the hops
and revalidate each destination before connecting. Configure a maintained
client with TLS verification, bounded time, response bytes and retries, and
credentials scoped to the approved destination. Never forward inbound cookies
or authorization indiscriminately. Set trusted egress proxies explicitly;
when a proxy resolves destinations, it must enforce the same policy. Align
network egress rules with these destinations and prevent unintended direct
or environment-selected proxy routes. See [OWASP SSRF prevention](https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html).

**Accept locally.** Inject a fake resolver and recording transport into the
actual request path, with all real network access disabled. Use inert
`service.example` fixtures and scripted permitted/disallowed address results.
An approved request reaches only the approved transport destination with the
intended method and headers. A refused initial destination, mixed DNS answer
or resolution failure makes no transport call. A refused redirect or retry
makes no connection to that target and stops further processing. Check allowed
redirects if required, timeout and byte-limit termination, and credential
isolation. Inspect recorded decisions without exposing values. These checks
do not prove real DNS, socket, proxy or firewall enforcement; identify any
layer the selected client cannot enforce before claiming the control is complete.

## Headers

Identify whether application middleware or the edge owns each response header.
Keep their effective policies consistent on successful, error and redirect
responses where applicable. Set the correct `Content-Type`,
`X-Content-Type-Options: nosniff` and an explicit `Referrer-Policy` appropriate
to the data. Choose framing rules for the documented embedding contract;
do not blindly deny required embeds. Avoid enabling obsolete XSS filters.
See [OWASP response headers](https://cheatsheetseries.owasp.org/cheatsheets/HTTP_Headers_Cheat_Sheet.html).

Inventory scripts, styles, images, fonts, frames, connections and form destinations
before tightening CSP. Preserve the existing enforced policy while staging
the candidate in `Content-Security-Policy-Report-Only`; report-only does not
block content. Review sanitized reports and required flows before promoting
the candidate to `Content-Security-Policy`, with a documented rollback.
Use framework-supported per-response nonces or maintained build hashes where
needed; do not reuse static nonces or add broad wildcards/inline allowances
merely to silence reports. Set `frame-ancestors` in the response header; it
does not inherit `default-src` and is not supported in a meta policy.
Retain [safe rendering](browser.md#xss). See [OWASP CSP guidance](https://cheatsheetseries.owasp.org/cheatsheets/Content_Security_Policy_Cheat_Sheet.html).

For [image previews](operations.md#uploads), include URLs created after a
file is selected. Check the effective [`img-src`](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Content-Security-Policy/img-src)
or its `default-src` fallback under each enforced policy. If a required
preview uses `blob:`, verify it in the target browser before changing CSP.
Scope any necessary allowance to images and retain existing approved
sources. Leave script permissions unchanged. If no browser ran, report
preview compatibility as unverified.

Confirm HTTPS and certificate ownership at the actual TLS terminator. Trust
forwarded host, scheme and client information only from the documented proxy
path whose ingress removes or overwrites client-supplied forwarded headers.
Use the framework's trusted-proxy contract, such as the [Express proxy guide](https://expressjs.com/en/guide/behind-proxies/), adapted to the project's version.
Follow the documented HTTP redirect/refusal policy; a redirect cannot undo
credentials already sent over HTTP. Emit HSTS only for external HTTPS
responses. Stage a new `max-age` according to rollout policy; enable
`includeSubDomains` only after all covered hosts support HTTPS. Preload is a
separate domain-wide commitment, not a default. HSTS is host-scoped, not
path-scoped, and removing the header does not clear a browser's cached policy.
An initial HTTP request is unprotected by HSTS unless the browser already
has a matching [cached or preloaded policy](https://datatracker.ietf.org/doc/html/rfc6797#section-14.6).
Do not assume non-browser clients enforce HSTS.
See [MDN HSTS](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Strict-Transport-Security).

**Accept locally.** With an in-process client and synthetic proxy metadata,
assert the effective header values on representative HTML, API, error and
redirect responses, including required framing and asset destinations.
Untrusted forwarded values must not change the trusted scheme or origin.
Verify the candidate report-only and enforced states separately, preservation
of the previous policy during staging, and HSTS scope/omission for HTTP.
Mocked responses establish configuration, not browser CSP/HSTS behavior,
certificate validity, edge delivery or compatibility of live integrations.
Leave those layers explicitly unverified; send no reports to live collectors.

## CORS

Use the existing middleware with documented origins, methods, request headers
and response headers exposed to scripts. Compare parsed origins by scheme,
host and effective port, never substring matching or unchecked reflection.
For credentialed requests return one approved origin and
`Access-Control-Allow-Credentials: true`, never `Access-Control-Allow-Origin: *`.
Reserve wildcard origin access for explicitly public, credential-free data.
Do not grant `null` origins by default; document any opaque-origin integration
and its separate access controls. When a response varies by origin, merge
`Origin` into `Vary` without removing existing fields, including on refusals.
See [MDN allowed origins](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Access-Control-Allow-Origin).

Handle preflight without requiring session credentials or doing business
work; permit only the approved method/header combination. Keep authentication,
[authorization](data.md#authorization) and [CSRF checks](browser.md#csrf) on
the actual operation. CORS governs browser response access, not whether every
request reaches the server. A missing `Origin` is not authorization. Preserve
normal same-origin and documented non-browser clients. CORS does not override
cookie or browser third-party policies. See [MDN CORS](https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/CORS).

**Accept locally.** Pass inert allowed and unlisted origins, `null`, no origin,
allowed/disallowed methods and headers through the actual middleware using
an in-process client. Allowed preflight and actual responses have the expected
headers; unlisted origins receive no CORS grant. Preflight performs no writes.
Credentialed responses never combine a wildcard origin with credentials;
origin-dependent responses retain all required `Vary` fields. Verify actual
authorization/CSRF refusals preserve state independently of CORS, while
documented clients still succeed. Header assertions do not prove browser
enforcement, cookie acceptance or intermediary cache behavior.
