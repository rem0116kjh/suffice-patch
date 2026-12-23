# Uploads, request budgets and dependencies

## Uploads

Trace the selected file from the picker to its last consumer. For a local
image preview, check the allowed format, input bytes and decoded dimensions
before saving. Release each [object URL](https://developer.mozilla.org/en-US/docs/Web/URI/Reference/Schemes/blob)
once its last consumer is done, including after cancellation, replacement
or failure. Keep a visible preview usable. If the image stays on the device,
check [local retention and deletion](data.md#privacy) and skip the server
steps below. If it is uploaded, validate it independently on the server.

**For image previews, verify in a browser.** Use an isolated profile, a small
synthetic image and the application's [enforced CSP](network.md#headers).
Select the file through the real picker control and confirm that the image
decodes and becomes visible. Cancel a replacement and check the previous
saved image survives. For a local-only flow, intercept outbound requests
in the test harness and assert the fixture stays on the device. Discard
request bodies and image contents after the check.

Use the application's approved file types and limits. Enforce permission
and applicable [CSRF protection](browser.md#csrf) before committing an
upload. Check the normalized extension and validate content with a
maintained format-aware parser. Treat the declared media type as a hint.
For images, also apply the required decoded size or dimension limits.
If policy permits archives, extract with a maintained library under limits
on entry count, per-entry and total expanded bytes, expansion ratio and
nesting. Keep every extracted path inside a temporary destination, refuse
links and validate each entry as a new upload.

Apply limits to actual bytes during ingestion, file count and aggregate
request size as appropriate. Stop before publishing excess data. Use a
server-generated storage key under a private, non-executable location
outside public web paths. Keep the submitted filename as display metadata
only when needed. Authorize downloads. Clean up temporary data and partial
records on failure.

Serve stored files with the server-validated `Content-Type`,
`X-Content-Type-Options: nosniff` and `Content-Disposition: attachment`,
with the display name encoded by the framework. Allow inline display only
for formats the product approves, and never render user HTML, SVG or XML
inline on the application origin; use an isolated, cookie-free content
origin when that is required. See the [header guidance](network.md#headers).
For exports opened in spreadsheet applications, apply the documented
formula-handling rule in the export serializer only, leaving stored values
and other formats unchanged.

**Verify locally.** Use a temporary directory or a fake private bucket and
small, inert fixtures. Cover an approved file, the exact size boundary,
one byte over, a disallowed format and a type disagreement. A rejected
upload leaves no published object, partial record or queued processing.
For an accepted file, check the generated storage location and permitted
retrieval with the expected `Content-Type`, `nosniff` and disposition
headers. For permitted archives, use small synthetic archives to check each
limit and an entry path outside the destination; refusal leaves nothing
extracted. See [OWASP file upload guidance](https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html).

## Limits

Establish which action consumes quota, which principal shares the budget,
the window or refill rule, and the intended response on exhaustion.
Use the existing framework or gateway limiter. Derive keys from the trusted
identity and operation. For anonymous traffic follow the project's trusted
proxy configuration. Keep personal data out of exposed counter keys.

Charge atomically before expensive work. Share the counter store when a
quota spans workers. Give counters a bounded lifetime and follow the
product's policy for store outages. Return HTTP `429` when a client quota
is exhausted. Supply `Retry-After` when the wait can be computed reliably.
Caches must not store the `429` response.

**Verify locally.** Use a fake clock and a small synthetic quota. Check
the last allowed action, the first refusal, a separate principal and
recovery after the configured reset or refill. Assert the refused action
does no protected work. Check the response and any retry delay. A local
counter test cannot establish distributed enforcement. See
[OWASP REST security](https://cheatsheetseries.owasp.org/cheatsheets/REST_Security_Cheat_Sheet.html)
and [RFC 6585 section 4](https://www.rfc-editor.org/rfc/rfc6585.html#section-4).

## Dependencies

Start with a reported package and a trusted vendor advisory or approved
fixed version. Check the relevant ecosystem, supported release line and
compatibility constraints. Trace a transitive package through the project's
lockfile to its owning dependency. Keep unrelated package upgrades out
of the change. If the fixed version is unknown, identify the missing
information and leave the release choice open.

Use the project's package manager and approved registry to update the
declaration and resolution together. Preserve integrity metadata and
review the lockfile changes. Respect the project's install-script policy.
Keep install credentials and private registry configuration out of reports.

**Verify locally.** Check the resolved version for each affected workspace
and dependency path. Use an isolated, locked installation when available
and run the affected behavior and compatibility tests. Record separately
what the declaration requests, what the lockfile resolves and what was
actually loaded. If only the manifest changed, leave resolution unverified.
See [OWASP software supply chain guidance](https://cheatsheetseries.owasp.org/cheatsheets/Software_Supply_Chain_Security_Cheat_Sheet.html).
