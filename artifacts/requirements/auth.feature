Feature: Authentication Flaws - Weak Login Flows, Password Reset Abuse, and Brute-Force Exposure

  This feature verifies the security controls surrounding the Authentication Flaws module in WebGoat.
  The module covers weaknesses classified under OWASP A07:2021 - Identification and Authentication
  Failures, including insecure login mechanisms, abusable password reset flows, and insufficient
  protection against brute-force attacks. Scenarios confirm that legitimate authentication works
  correctly, that boundary conditions are handled gracefully, and that common exploitation techniques
  such as credential stuffing, password reset token tampering, and brute-force login are either
  prevented or exposed as vulnerabilities in the training context.

Background:
  Given the user has navigated to the WebGoat authentication flaws module
  And the login page is fully loaded and ready to accept input

Scenario: Nominal - Successful login with valid credentials
  Given a registered user account exists with a known username and password
  When the user enters the correct username into the username field
  And the user enters the correct password into the password field
  And the user submits the login form
  Then the application should authenticate the user successfully
  And the user should be redirected to the authenticated home page
  And a valid session token should be present in the browser session

Scenario: Nominal - Successful password reset using a legitimate reset flow
  Given a registered user account exists with a valid email address on file
  When the user navigates to the password reset page
  And the user submits the registered email address to request a reset link
  Then the application should confirm that a reset email has been sent
  And when the user follows the reset link with the valid token
  And the user enters a new password that meets complexity requirements
  Then the password should be updated successfully
  And the user should be able to log in with the new password

Scenario: Nominal - Logout invalidates the session
  Given the user is currently logged in with a valid session
  When the user clicks the logout button
  Then the session token should be invalidated server-side
  And any subsequent request using the old session token should be rejected
  And the user should be redirected to the login page

@edge-case
Scenario: Edge case - Login attempt with empty username and password fields
  Given the user is on the login page
  When the user submits the login form without entering any credentials
  Then the application should display a validation error message
  And the user should not be authenticated
  And no session token should be created

@edge-case
Scenario: Edge case - Login attempt with an extremely long username input
  Given the user is on the login page
  When the user enters a username consisting of five hundred repeated characters
  And the user enters an arbitrary password
  And the user submits the login form
  Then the application should handle the oversized input without crashing or exposing a stack trace
  And the user should receive an appropriate error response
  And no session token should be created

@edge-case
Scenario: Edge case - Password reset request submitted with an unregistered email address
  Given the user navigates to the password reset page
  When the user submits an email address that does not correspond to any registered account
  Then the application should respond with the same confirmation message shown for valid emails
  And no information about whether the account exists should be disclosed
  And no reset token should be generated or sent

@edge-case
Scenario: Edge case - Reuse of an already-consumed password reset token
  Given a password reset token has been generated and successfully used once
  When the user attempts to submit the same reset token a second time with a new password
  Then the application should reject the request as an invalid or expired token
  And the user should receive an appropriate error message
  And the password should not be changed a second time

@attack
Scenario: Attack - Brute-force login with a list of common passwords against a known username
  Given a valid username is known to the attacker
  When the attacker submits rapid sequential login requests using a series of common passwords
  Then the application should detect the repeated failed login attempts
  And the account or source IP should be temporarily locked out or rate-limited after exceeding the threshold
  And a CAPTCHA challenge or lockout notice should be presented to prevent further attempts

@attack
Scenario: Attack - Password reset token tampering to hijack another user account
  Given the attacker has obtained a valid password reset token issued to their own account
  When the attacker modifies the token or associated user identifier parameter to reference a different user account
  And the attacker submits the tampered reset request with a new password of their choosing
  Then the application should validate the token binding to the original requesting user
  And the tampered request should be rejected without changing the target account password
  And an appropriate security error should be returned

@attack
Scenario: Attack - Credential stuffing using previously breached username and password pairs
  Given the attacker has a list of username and password combinations from a known data breach
  When the attacker submits multiple login attempts using those breached credential pairs in rapid succession
  Then the application should detect anomalous login patterns across multiple accounts
  And the repeated failed or suspicious attempts should be rate-limited or blocked
  And no unauthorized session should be established for any of the target accounts

@attack
Scenario: Attack - Authentication bypass by manipulating the session token after login
  Given the user has logged in and received a session token
  When the attacker modifies the session token value to attempt to impersonate a different user or elevate privileges
  And the attacker submits a request to a protected resource using the forged token
  Then the application should reject the manipulated token as invalid
  And the attacker should not gain access to the protected resource or another user's data
  And the session should be invalidated or an authentication error returned
