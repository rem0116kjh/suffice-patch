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

Omit `Domain` for host-only scope. Choose the necessary path. A `__Host-`
cookie must be set from an HTTPS origin with `Secure`, `Path=/` and no
`Domain`; browsers reject it otherwise, so check every environment that
issues it. Preserve the existing cookie name unless the change includes a
migration plan.

**Verify locally.** Parse synthetic create, renew and clear responses.
Check protection flags on issuance and renewal. For deletion, verify the
same cookie name, path and domain scope and an effective expiry such as
`Max-Age=0`. A framework may omit issuance flags on the empty directive.
Assert individual attributes without recording values or full headers.
State separately whether a real browser exercised the intended navigation.
See [MDN on Set-Cookie](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Set-Cookie)
and [OWASP session guidance](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html).

## Sessions

After authentication or a privilege change, issue a new session identifier
and invalidate the previous server record with the framework's operation,
such as Django `login()` or `cycle_key()`, express-session `regenerate()`,
Spring Security session-fixation protection or PHP
`session_regenerate_id(true)`. Extending an expiry is not regeneration.
Apply the project's idle interval and maximum lifetime on the server. Activity can move the idle deadline but must preserve the
absolute deadline. Invalidate the server record on logout and expire the
matching browser cookie. For stateless credentials, document the actual
expiry and revocation mechanism before promising immediate sign-out.

**Verify locally.** Use the framework's test session store and a fake clock.
On sign-in and privilege change, assert through the test store that a new
record holds the session and the previous record no longer exists; compare
handles in memory only. Check permitted activity before each deadline and
expiry at the boundary. Include an active session that reaches its maximum
lifetime. On logout, assert store invalidation and the clearing directive
separately. Never print, log or replay an identifier in a request.
See [OWASP session lifecycle](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html).

## XSS

Choose output handling for the actual rendering context. Use template
autoescaping or a text node such as `textContent` on an ordinary display
element for plain text. Pass the original text once. Keep data out of inline
scripts, event handlers and styles. When a script needs server data, use the
framework's safe serializer, such as Django `json_script`, and read it as
data. For links, validate the destination and scheme against the feature's
policy before assigning a URL.

Treat raw-HTML escape hatches as review points: `dangerouslySetInnerHTML`,
`v-html`, Svelte `{@html}`, Angular `bypassSecurityTrust*`, Django `|safe`
or `mark_safe`, Jinja `|safe` or `Markup`, and DOM `innerHTML`,
`outerHTML`, `insertAdjacentHTML` or `document.write`. Use them only for
sanitized output as described below.

If formatting is a product requirement, use a maintained HTML sanitizer
with an explicit set of allowed elements, attributes and URL schemes.
Render its result through the project's designated HTML component. Avoid
concatenating other markup after sanitization.

**Verify locally.** Render a label such as `Tea & <Mint>` with the actual
component or template. Assert the original visible text, the intended node
structure and no double encoding. For rich text, verify allowed emphasis
survives and an unapproved formatting element is omitted. For serialized
data, assert a value containing `</script>` round-trips as data. Exercise the
link policy separately. See [OWASP output handling](https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html).

## CSRF

Determine whether a browser sends authentication automatically. For
cookie-authenticated writes, use the framework's CSRF middleware and form
or request integration. Validate on the server before any mutation. Keep
read-only HTTP methods free of state changes. Apply the same policy to
browser uploads, JavaScript writes and sign-in and sign-out actions, using
the framework's pre-session token for login forms. Keep tokens out of URLs
and logs.

Treat `SameSite` as an additional safeguard. If the framework supports it,
`Sec-Fetch-Site` or `Origin` checks can refuse cross-site unsafe requests
early, such as Go `http.CrossOriginProtection` or the framework's
trusted-origin setting. They supplement the existing tokens. Document how
absent headers are handled: older browsers and non-browser clients may send
neither, so such requests must still pass the token check or a separate
non-cookie authentication contract. Distinguish a client that sends
explicit authorization headers from cookie-based clients. If both methods
are supported, preserve protection on the cookie path. Keep any existing
exceptions narrowly tied to their separate authentication contracts.

**Verify locally.** Enable the real CSRF checks in the framework's test
client. A valid synthetic form must perform its intended write once. With
validation absent or failed, assert the expected refusal and unchanged
records, storage and job queue. Include the login form. If origin checks are
enabled, send synthetic `Sec-Fetch-Site` and `Origin` values: a cross-site
unsafe request is refused without side effects, a same-origin one succeeds,
and one with neither header follows the documented rule. A mocked validator
checks handler behavior only. See [OWASP CSRF prevention](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html).
