# Uploads, request budgets and dependencies

## Uploads

Use the application's approved file types and limits. Enforce permission
and applicable [CSRF protection](browser.md#csrf) before committing an
upload. Check the normalized extension and validate content with a
maintained format-aware parser. Treat the declared media type as a hint.
For images, also apply the required decoded size or dimension limits.

Apply limits to actual bytes during ingestion, file count and aggregate
request size as appropriate. Stop before publishing excess data. Use a
server-generated storage key under a private, non-executable location
outside public web paths. Keep the submitted filename as display metadata
only when needed. Authorize downloads. Clean up temporary data and partial
records on failure.

**Verify locally.** Use a temporary directory or a fake private bucket and
small, inert fixtures. Cover an approved file, the exact size boundary,
one byte over, a disallowed format and a type disagreement. A rejected
upload leaves no published object, partial record or queued processing.
For an accepted file, check the generated storage location and permitted
retrieval. See [OWASP file upload guidance](https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html).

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
Avoid caching the rejection.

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
