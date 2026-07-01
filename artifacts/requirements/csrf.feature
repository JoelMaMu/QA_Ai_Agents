Feature: Cross-Site Request Forgery (CSRF) Protection
  This feature verifies that the WebGoat CSRF module correctly demonstrates
  the risks of forged state-changing requests submitted without valid
  anti-CSRF tokens. It tests the application's behaviour under legitimate
  usage, boundary input conditions, and active CSRF exploitation attempts,
  aligned with OWASP A01:2021 - Broken Access Control. The scenarios ensure
  that the module teaches users to identify missing or bypassable CSRF
  protections and that genuine requests are handled appropriately.

Background:
  Given the user is authenticated to WebGoat with valid credentials
  And the user has navigated to the Cross-Site Request Forgery module

@nominal
Scenario: Legitimate state-changing request submitted with a valid CSRF token
  Given the user is on the CSRF lesson page
  And a valid anti-CSRF token is present in the request form
  When the user fills in the form with acceptable input values
  And the user submits the form using the legitimate submit action
  Then the application should accept the request
  And the response should indicate the action was completed successfully
  And no CSRF warning or error message should be displayed

@edge-case
Scenario: State-changing request submitted with an expired or reused CSRF token
  Given the user is on the CSRF lesson page
  And the user obtains a one-time anti-CSRF token from the form
  When the user submits the form once with the original token
  And the user attempts to reuse the same token to submit the form a second time
  Then the application should reject the second submission
  And an appropriate error or warning message should be displayed
  And no state change should be recorded for the second request

@edge-case
Scenario: State-changing request submitted with an empty CSRF token field
  Given the user is on the CSRF lesson page
  And the anti-CSRF token field exists in the form
  When the user clears the anti-CSRF token field leaving it empty
  And the user submits the form
  Then the application should reject the request
  And the response should indicate that a valid CSRF token is required
  And no unintended state change should occur in the application

@attack
Scenario: Forged cross-origin request submitted without any CSRF token
  Given an attacker has crafted a forged HTML form that targets the CSRF lesson endpoint
  And the forged form does not include a valid anti-CSRF token
  And the victim user is currently authenticated to WebGoat in their browser session
  When the forged form is submitted on behalf of the victim without their knowledge
  Then the application should detect the absence of a valid anti-CSRF token
  And the application should reject the forged request
  And the lesson should highlight that the request was blocked due to missing CSRF protection

@attack
Scenario: Forged request attempts to exploit a missing CSRF protection on a state-changing action
  Given the user is on the CSRF lesson page demonstrating an unprotected endpoint
  And the endpoint does not enforce any anti-CSRF token validation
  When the user simulates a cross-site forged POST request to the unprotected endpoint
  And the forged request carries only the victim session cookie without a CSRF token
  Then the application should process or flag the request to demonstrate the CSRF vulnerability
  And the lesson feedback should confirm that the forged request succeeded due to missing protection
  And the module should indicate the correct remediation is to add anti-CSRF token validation
