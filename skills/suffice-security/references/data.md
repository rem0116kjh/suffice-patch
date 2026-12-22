# Queries, permissions and personal data

## SQL

Use the existing driver's parameter binding or the ORM's expression API.
Keep the SQL template separate from all values, including stored text,
filters and pagination values. For a variable-length list, use the
library's collection binding or one placeholder per entry. Define what an
empty list should mean. Apply the same rule to raw queries inside an ORM.

Columns, table names and sort directions belong to the query structure.
Map supported user choices to fixed, application-owned expressions and
handle unknown choices according to the API contract. Avoid string
interpolation and manual quoting of values. Keep the ownership constraint
in the query when the application requires it.

**Verify locally.** Use a disposable database or a recording adapter with
synthetic names such as `O'Neil` and `김하늘`. Check that the intended rows
round-trip and filter correctly. At the driver boundary, confirm that the
statement shape stays fixed for the same operation and values are supplied
separately. Test the supported sort options and the defined handling of an
unknown option. Record counts or assertions without printing bound data.
See [OWASP SQL injection prevention](https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html).

## Authorization

Translate the requirement into an actor, action, resource and organization
or tenant. Derive identity and membership from the trusted server context.
Use the project's policy layer at the operation boundary, including list,
detail, export and mutation paths relevant to the request. Deny actions
without a matching grant. Keep UI visibility consistent with the server.

Scope lookups and writes to the allowed records. Apply permissions before
pagination, totals and serialization. For updates, explicitly select the
fields that may change. Keep ownership and administrative fields under
server control. Preserve the project's response convention for forbidden
or undisclosed objects.

**Verify locally.** With synthetic identities, cover the allowed owner or
role, a role without the grant and another tenant where applicable. Assert
the exact returned set, counts and allowed fields. Verify rejected changes
leave stored records, files and queued work untouched. Keep required audit
events. See [OWASP authorization](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html)
and [API property authorization](https://owasp.org/API-Security/editions/2023/en/0xa3-broken-object-property-level-authorization/).

## Privacy

Build each response, export and error from the fields approved for its
recipient. Apply the same field choices to nested objects and arrays.
Preserve the difference between an absent field and an allowed null value.
Keep the original record intact for other authorized uses.

For data kept on the device, identify what must survive a reload and who
shares the browser profile. Cache only the fields the feature uses. When
migrating a cache, check that obsolete copies disappear as specified.
Handle both [blocked storage access](https://developer.mozilla.org/en-US/docs/Web/API/Window/localStorage)
and [failed writes](https://developer.mozilla.org/en-US/docs/Web/API/Storage/setItem).
Keep the last good copy if a replacement fails. Report partial deletion
accurately and preserve unrelated preferences.

**Check persistence locally.** In a temporary profile, save a synthetic
value and reload. Seed any documented legacy keys and one unrelated setting.
Delete through the product UI, then reload and verify the intended keys
and rendered copies are gone and the unrelated setting remains. Check
unavailable storage, a full quota and an interrupted delete separately
with a fake store. A cleared preview alone cannot establish deletion.

Use structured log fields for an event, outcome and approved correlation
reference. Exclude credentials, cookie values, session identifiers, raw
bodies and unnecessary personal data before they reach the logger or
telemetry exporter. Where masking is required, follow the specified
display rule. Keep error messages useful without copying private exception
details into user-visible responses.

**Verify locally.** Put unique synthetic markers in private fields. Exercise
success and failure through the actual serializer and capture local log
output. Assert exact permitted fields for each role, correct nested values,
unchanged input, no private markers in output and presence of useful
diagnostics. Keep captured fixtures out of the final report. See
[OWASP logging guidance](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html).
