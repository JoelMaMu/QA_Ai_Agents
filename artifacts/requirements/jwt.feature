Feature: JSON Web Token Vulnerabilities
  As a security engineer auditing WebGoat's JWT module,
  I want to verify that the application correctly validates JWT signatures,
  algorithm choices, and token integrity,
  so that weaknesses falling under OWASP A02:2021 (Cryptographic Failures) —
  such as algorithm confusion attacks, unsigned token acceptance, and
  claim tampering — are detected, demonstrated, and understood in an
  authorized training context.

Background:
  Given the user is authenticated to WebGoat with valid credentials
  And the user has navigated to the JSON Web Token Vulnerabilities module

Scenario: @nominal Authenticated user accesses a protected resource with a valid JWT
  Given the user has received a properly signed JWT using an approved algorithm
  And the token contains accurate and unmodified claims for the current user
  When the user submits a request to a protected endpoint presenting that token
  Then the application accepts the token as valid
  And the user is granted access to the requested resource
  And no error or rejection message is displayed

Scenario: @edge-case Submitting a JWT with an empty or missing signature field
  Given the user holds a JWT whose signature segment has been removed entirely
  And the header and payload sections remain structurally intact
  When the user submits a request to a protected endpoint presenting the malformed token
  Then the application rejects the token
  And the user receives an authentication failure or invalid token message
  And access to the protected resource is denied

Scenario: @edge-case Submitting a JWT with an excessively long payload claim value
  Given the user constructs a JWT with a valid signature
  And one of the payload claims contains a string value of several thousand characters
  When the user submits a request to a protected endpoint presenting that token
  Then the application either rejects the oversized token gracefully
  Or accepts it without granting unintended elevated privileges
  And no unhandled server error or stack trace is exposed to the user

Scenario: @attack JWT algorithm confusion attack using the none algorithm
  Given the user has obtained a legitimately signed JWT
  And the user tampers with the token header to set the algorithm field to none
  And the user removes the signature from the token entirely
  And the user modifies a payload claim to escalate their role or identity
  When the user submits the tampered token to a protected endpoint
  Then the application rejects the token as invalid
  And the manipulated role or identity claim is not honoured
  And access requiring elevated privileges is denied

Scenario: @attack JWT algorithm confusion attack switching from RS256 to HS256
  Given the user has obtained a JWT signed with an asymmetric RS256 algorithm
  And the user re-signs the token using HS256 with the server's known public key as the HMAC secret
  And the user modifies a payload claim to assume administrative privileges
  When the user presents the re-signed token to a protected endpoint
  Then the application detects the algorithm mismatch or invalid signature
  And the token is rejected without granting the requested access
  And an appropriate authentication error is returned to the user

Scenario: @attack JWT payload tampering to escalate user role without re-signing
  Given the user has a valid JWT issued for a regular non-privileged account
  And the user decodes the token and alters a role or group claim to indicate administrator status
  And the user does not update the token signature to reflect the changed payload
  When the user submits the tampered token to an endpoint that enforces role-based access control
  Then the application validates the signature against the payload
  And detects that the signature no longer matches the modified claims
  And denies access while returning an invalid token error message
