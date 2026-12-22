# Account identity controls

## Recovery and MFA

Identify the existing authentication provider or maintained library, supported
version, identity/tenant boundary, permitted recovery channels and required
MFA assurance. Keep federated identities under their documented provider's
recovery flow. Delegate reset/recovery token issuance, storage, expiry,
single-use consumption and factor verification to that provider/library.
Never invent token formats, cryptographic algorithms or a parallel identity
store. If a required capability is missing, report the gap without silently
substituting a weaker flow.

Return the same public status and message for known and unknown accounts,
with comparable processing paths instead of an account-dependent early exit.
Apply the project's [request and attempt limits](operations.md#limits),
including delivery limits. Keep the account unchanged until verification
succeeds. Build recovery links from the configured trusted HTTPS origin and
approved return destinations, never arbitrary request host/forwarded values.
Keep reset pages free of third-party tracking, apply
`Referrer-Policy: no-referrer`, and exclude secrets from logs and telemetry.
Let the provider enforce account/purpose binding, expiry and single use,
including concurrent completion and its documented reissue policy. After success, use the normal
sign-in/MFA flow, apply the documented session revocation policy and notify
the established recovery channel without including secrets. See [OWASP password recovery](https://cheatsheetseries.owasp.org/cheatsheets/Forgot_Password_Cheat_Sheet.html).

Require provider-verified enrollment before marking a factor active. Enforce
the documented MFA requirement at the server operation boundary; an enrolled
factor or a client-side success flag is not evidence of a completed challenge.
Bind verified assurance to the intended identity, tenant, session and action
as the provider contract requires.
Use fresh reauthentication with an existing factor for replacement or removal;
an active session alone is insufficient. Lost-factor cases must follow the
established recovery process with its required identity evidence. A password
reset must not silently disable MFA or grant full assurance. Use provider
recovery codes with its single-use lifecycle, notify factor changes, and
apply session/recovery-artifact revocation required by policy. Preserve
documented accessibility and support paths without lowering their assurance.
See [OWASP MFA lifecycle](https://cheatsheetseries.owasp.org/cheatsheets/Multifactor_Authentication_Cheat_Sheet.html)
and the existing [session control](browser.md#sessions).

**Accept locally.** Exercise the actual handlers with synthetic identities,
inert handles, a scripted fake provider, fake notification sink, temporary
state and a fake clock; disable real DNS, sockets, email and SMS. Cover:

- Known/unknown-account requests with identical public status/message and
  comparable scheduled work; request and delivery limits at the boundary.
- Provider success, invalid, expired, already-consumed, wrong-account/purpose,
  throttled and unavailable outcomes. Before expiry, a permitted completion
  changes only the intended account once; at expiry or on refusal, account,
  factor and session state remain unchanged. Check the configured reissue
  outcome and required notifications, revocation calls and secret-free logs.
- Enrollment pending/verified, missing or failed challenge, fresh/stale
  reauthentication and approved lost-factor recovery. Only verified assurance
  permits the intended operation; another identity/tenant receives no grant.
  Factor changes require their documented evidence and notification, and
  password recovery preserves MFA requirements.

A fake provider establishes the application's handling of its contract; it
does not prove real token validation, atomic single use, delivery, authenticators
or provider-side revocation. Fake-clock checks do not establish real-world
timing equivalence. Record these gaps and the provider/version assumptions;
do not use real accounts, codes or credential collection to close them.
