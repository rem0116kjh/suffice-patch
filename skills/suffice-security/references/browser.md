# Browser and session controls

## Cookies

Identify the session cookie by its purpose. Apply the framework's production
HTTPS settings to issuance and renewal. Set `Secure` and `HttpOnly` for the
session identifier. Keep a separate browser-readable CSRF helper cookie
usable when the framework requires one.

Choose `SameSite` explicitly. Prefer `Strict` when all required flows support
it. Consider `Lax` for top-level navigation from another site. Reserve `None`
with `Secure` for a documented cross-site requirement and retain the
[CSRF control](#csrf). Confirm the actual callback method and browser context
before changing a federated sign-in or embedded flow.

Omit `Domain` for host-only scope. Choose the necessary path. An HTTPS
`__Host-` cookie requires `Secure`, `Path=/` and no `Domain`. Preserve the
existing cookie name unless the change includes a migration plan.

**Verify locally.** Parse synthetic create, renew and clear responses.
Check protection flags on issuance and renewal. For deletion, verify the
same cookie name, path and domain scope and an effective expiry such as
`Max-Age=0`. A framework may omit issuance flags on the empty directive.
Assert individual attributes without recording values or full headers.
State separately whether a real browser exercised the intended navigation.
See [MDN on Set-Cookie](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Set-Cookie)
and [OWASP session guidance](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html).

## Sessions

Use the session manager's renewal operation after authentication or a
privilege change. Apply the project's idle interval and maximum lifetime
on the server. Activity can move the idle deadline but must preserve the
absolute deadline. Invalidate the server record on logout and expire the
matching browser cookie. For stateless credentials, document the actual
expiry and revocation mechanism before promising immediate sign-out.

**Verify locally.** Use the framework's test session store and a fake clock.
Check the renewal event, permitted activity before each deadline and expiry
at the boundary. Include an active session that reaches its maximum lifetime.
On logout, assert store invalidation and the clearing directive separately.
Use observable state or callbacks without capturing or replaying identifiers.
See [OWASP session lifecycle](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html).

## XSS

Choose output handling for the actual rendering context. Use template
autoescaping or a text node such as `textContent` on an ordinary display
element for plain text. Pass the original text once. Keep data out of inline
scripts, event handlers and styles. For links, validate the destination and
scheme against the feature's policy before assigning a URL.

If formatting is a product requirement, use a maintained HTML sanitizer
with an explicit set of allowed elements, attributes and URL schemes.
Render its result through the project's designated HTML component. Avoid
concatenating other markup after sanitization.

**Verify locally.** Render a label such as `Tea & <Mint>` with the actual
component or template. Assert the original visible text, the intended node
structure and no double encoding. For rich text, verify allowed emphasis
survives and an unapproved formatting element is omitted. Exercise the link
policy separately. See [OWASP output handling](https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html).

## CSRF

Determine whether a browser sends authentication automatically. For
cookie-authenticated writes, use the framework's CSRF middleware and form
or request integration. Validate on the server before any mutation. Keep
read-only HTTP methods free of state changes. Apply the same policy to
browser uploads and JavaScript writes. Keep tokens out of URLs and logs.

Treat `SameSite` as an additional safeguard. Distinguish a client that sends
explicit authorization headers from cookie-based clients. If both methods
are supported, preserve protection on the cookie path. Keep any existing
exceptions narrowly tied to their separate authentication contracts.

**Verify locally.** Enable the real CSRF checks in the framework's test
client. A valid synthetic form must perform its intended write once. With
validation absent or failed, assert the expected refusal and unchanged
records, storage and job queue. A mocked validator checks handler behavior
only. See [OWASP CSRF prevention](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html).
