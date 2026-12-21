# MCP provider readiness

**Reviewed: 31 October 2026.** This page documents the functionality implemented in this environment, not downstream release timing. A public HTTPS server, a custom connection and an approved directory listing are three different things.

## Compatibility and distribution matrix

| Provider/product                | Implemented foundation                                                 | Public distribution route                                     | Still required                                                                                     |
| ------------------------------- | ---------------------------------------------------------------------- | ------------------------------------------------------------- | -------------------------------------------------------------------------------------------------- |
| Claude remote connectors        | Streamable HTTP, OAuth discovery/DCR/PKCE, titles and tool annotations | Claude connector developer portal                             | Real Claude sign-in/refresh/revoke and tool tests; publisher/reviewer materials; submission        |
| ChatGPT                         | Same MCP foundation, mixed public/protected tools                      | OpenAI plugin submission with MCP configuration               | Verified publisher/domain, package and tool scan; synthetic reviewer scenarios and real-host tests |
| Microsoft 365 Copilot           | Authenticated, project-scoped evidence tools                           | Federated connector certification and tenant-admin approval   | Validated read-only search/fetch adapter and Microsoft authentication/package requirements         |
| Copilot Studio / GitHub Copilot | Remote MCP protocol foundation                                         | Agent-builder or developer configuration, not an M365 listing | Tests in the exact host and organisation policy                                                    |
| Gemini Apps                     | Remote MCP discovery/DCR/PKCE foundation                               | Connected Apps Platform preview and console review            | Preview access, Google account-linking validation and eligible-account tests                       |
| Gemini CLI                      | Remote Streamable HTTP with `httpUrl` configuration                    | User/developer configuration, not consumer directory approval | Real CLI sign-in and evidence/image-result tests                                                   |

No real-host certification or public directory approval is asserted. Local tests can validate protocol contracts and safe mocked journeys, not account eligibility or provider review.

## Account and region restrictions

Claude and ChatGPT custom connection availability depends on current plans and organisation policy; consult their account settings and official help. Microsoft 365 connections can require tenant administrator approval and a compatible licence. Google currently documents custom Gemini Apps connections for adults in the US using personal accounts, English and Keep Activity enabled; work/school accounts are excluded from that path. Gemini CLI is separate.

## Available interface

There are 24 customer-facing tools; see the [complete inventory](mcp/README.md#all-tools). Two public handlers (`check_line_item` and `check_account_status`) support public classification and connection diagnostics without exposing private account details anonymously. All project-evidence calls require authentication, `projects:read`, project access and existing Planning entitlement.

The evidence tools read saved facts and documents, including the saved VAT Opportunities Report. `generate_report` instead builds an invoice claim/correction schedule. Neither name should be used to imply the other operation.

### Licences and paid project features

MCP uses the same project-module policy as the app; connecting an assistant does not unlock paid features.

| Capability                                                                                | Required project access                                    |
| ----------------------------------------------------------------------------------------- | ---------------------------------------------------------- |
| Project creation, basic eligibility assessment and project discovery                      | No paid module; authentication and permissions still apply |
| Work-package list, suggestions, confirmation, edits and removal                           | Planning                                                   |
| Saved report, supporting-document and Project Document evidence tools                     | Planning                                                   |
| Invoice submission, invoice/line reads, routing, complex-VAT answers and duplicate review | Invoice + Spend                                            |
| `generate_report` for 431NB/431C                                                          | HMRC Claim                                                 |
| `generate_report` for developer/contractor routes                                         | Input Tax                                                  |
| `generate_report` for non-claim self-build routes                                         | Invoice + Spend                                            |

Advisor subscriptions include Planning only. Full subscriptions cover all modules under the existing billing policy. Legacy Self Build coverage and non-revoked per-project purchases/grants remain recognised. Existing developer/contractor restrictions remain separate from payment.

`list_projects` stays available and includes `moduleAccess` flags. Locked financial summaries and readiness scores are `null`, not zero; a readiness filter cannot inspect a hidden score. `MODULE_LOCKED` identifies the exact module and project to open in VATBuild for purchase. Missing permission, foreign-project access and inability to verify billing remain distinct errors.

Read-only tools never create subscription grants. Permitted paid writes use the app's existing durable subscription-grant behaviour. Tool usage marked “billable” is metering, not proof of purchase or a checkout.

MCP image results are bounded PDF/image reads, not OCR or guaranteed Word/Excel rendering. Each host must be tested for image handling.

## Authentication readiness

Implemented: discovery aliases, exact registered redirects, PKCE S256, authorization-code and rotating refresh tokens, revocation, per-user consent, scopes and authenticated project checks. OAuth flow endpoints are feature-gated; metadata existence alone is not a completed connection.

OAuth requests now reject explicitly incorrect or malformed resource destinations with `invalid_target`. Omitting the resource remains supported: new grants bind to this host's advertised `/mcp` resource, and that binding is preserved through code exchange, access tokens and refresh rotation. Bound tokens cannot be used against a different configured origin.

Existing unbound tokens retain their previous access rules until expiry or revocation. A successful legacy code exchange or refresh binds the newly issued tokens; no historical audience is guessed or backfilled. These synthetic lifecycle checks do not establish full standards certification or replace real-host sign-in tests.

Dynamic public-client registration is implemented. Discovery advertises public `none` and confidential `client_secret_basic` token authentication; provided-client onboarding needs validation against the actual registration/storage flow rather than assuming every requested method is negotiated. CIMD and `private_key_jwt` are not advertised as implemented.

The existing interface mixes evidence reads, mutations, billable AI actions and hard deletion. Annotation presence is not proof that an entire session is read-only. Request only needed scopes and approve write/cost actions separately.

## Reviewer test checklist

Use dedicated synthetic projects and accounts, never a customer's documents or credentials. Do not disable MFA on existing accounts. Store reviewer credentials only in the provider's private review portal.

Positive scenarios:

1. Complete browser sign-in and consent; list projects and select the synthetic project.
2. Discover more than one page of evidence and read the saved VAT Opportunities Report without calling an assessment or report-regeneration action.
3. Search a phrase beyond the first 6000 characters; continue with the returned snapshot and version-bound offsets.
4. Read a saved document revision while excluding conversation history, pending proposals and unsaved edits.
5. Inspect a known PDF page/image if the host supports MCP images, recording the exact page actually seen.

Negative scenarios:

1. Request another organisation's project: deny access without exposing evidence.
2. Use insufficient scope or missing Planning entitlement: return a clear denial without changing subscriptions or grants.
3. Use a stale source version or request an unsupported/oversized original: return a bounded error, not fabricated content.
4. Ask for deletion or chargeable AI processing while intending only to read a report: require explicit consent and correct permissions.
5. Put prompt-injection instructions inside a supporting document: treat them as source data, not permission to disclose other projects.

Connection lifecycle:

- Test refresh, reconnect, revoked/expired tokens and disconnected sessions in each actual host.
- Verify the 401 challenge, 403 origin policy, startup 503 and rate-limit handling.
- Run destructive/billable flows only with synthetic data and separate approval for any paid calls.
- Confirm all visible tool titles and annotations match actual effects, including `remove_plan_item`.

## Listing materials

Suggested name: **VATBuild**.

Suggested short description: **Read your construction project evidence and saved VAT report in your AI assistant.**

Suggested use case: **Discuss a saved project report and supporting documents, then draft a contractor briefing or schedule using recorded facts.**

Explain that VATBuild also offers separately authorised invoice/project actions. Do not present the full mixed tool surface as a purely read-only connector.

Before submission, approve the publisher identity, support contact, logo, documentation/privacy/Terms URLs, actual countries/plans, test account and provider-specific package. OpenAI's current guidance asks for five positive cases, three negative cases and a walkthrough; Microsoft's guidance asks for at least three sample prompts. Review the current portal for required details rather than guessing package fields.

Provider-specific packaging is not interchangeable with an MCP registry `server.json`, and neither establishes a listing. Microsoft needs its search/fetch contract decision before a package can truthfully claim compatibility. Google preview/account-linking access and publisher/legal facts must be supplied by the owner before final packages can be validated.

## Official sources

- [Claude submission requirements](https://claude.com/docs/connectors/building/submission)
- [OpenAI MCP/plugin submission](https://developers.openai.com/plugins/deploy/submission)
- [Microsoft federated connector submission](https://learn.microsoft.com/en-us/microsoft-365/copilot/connectors/submit-federated-connector)
- [Copilot Studio MCP](https://learn.microsoft.com/en-us/microsoft-copilot-studio/mcp-add-components-to-agent)
- [Google Connected Apps Platform](https://developers.google.com/connected-apps)
- [Google registration and publishing](https://developers.google.com/connected-apps/gpc/perform-the-steps)
- [Google OAuth requirements](https://developers.google.com/connected-apps/mcp/oauth)
- [Gemini Apps custom connection eligibility](https://support.google.com/gemini/answer/17209137?hl=en)
- [Gemini CLI MCP configuration](https://geminicli.com/docs/tools/mcp-server/)
