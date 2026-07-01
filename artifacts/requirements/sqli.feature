Feature: SQL Injection - WebGoat Training Module
  This feature verifies the security controls and vulnerability demonstrations
  for classic, blind, and numeric SQL injection as covered by the WebGoat SQL
  Injection module. Testing is performed under OWASP A03:2021 - Injection,
  which identifies injection flaws as a critical risk when untrusted data is
  sent to an interpreter as part of a command or query. Scenarios confirm that
  legitimate flows behave correctly, boundary inputs are handled gracefully,
  and that the training application correctly demonstrates the impact of
  unsanitised SQL input reaching the database layer.

Background:
  Given the user is authenticated to WebGoat with valid credentials
  And the user has navigated to the SQL Injection module

@nominal
Scenario: Legitimate user retrieves their own account information using a valid numeric ID
  Given the user is on the account lookup lesson page
  When the user enters their own valid numeric user ID into the search field
  And the user submits the lookup form
  Then the application returns the account record matching that user ID
  And no database error message is displayed
  And the response contains only the expected user record

@nominal
Scenario: Authenticated user completes a string-based query with well-formed input
  Given the user is on the string query lesson page
  When the user enters a properly formatted name value into the name search field
  And the user submits the search form
  Then the application displays the matching records for that name
  And the result set does not include records belonging to other users
  And no SQL syntax or stack trace information is exposed in the response

@edge-case
Scenario: Search field receives an empty string submission
  Given the user is on the account lookup lesson page
  When the user clears the search field leaving it blank
  And the user submits the lookup form
  Then the application displays a validation message indicating the field is required
  And no database query is executed against the backend
  And no error details or stack trace are returned to the user

@edge-case
Scenario: Search field receives an abnormally long input string
  Given the user is on the account lookup lesson page
  When the user enters a string of five hundred repeated alphabetic characters into the search field
  And the user submits the lookup form
  Then the application rejects or truncates the input without crashing
  And the response does not contain any database error or exception detail
  And the application remains available for subsequent requests

@edge-case
Scenario: Numeric ID field receives a non-numeric value
  Given the user is on the account lookup lesson page
  When the user enters a plain alphabetic string into the numeric ID search field
  And the user submits the lookup form
  Then the application returns an input validation error
  And the error message does not reveal the underlying SQL query or database structure
  And no records are returned

@attack
Scenario: Attacker attempts classic string SQL injection to bypass authentication
  Given the user is on the authentication bypass lesson page
  When the attacker enters a classic SQL injection payload into the username field
  And the attacker appends a comment sequence to terminate the remaining query logic
  And the attacker submits the login form
  Then the WebGoat lesson marks the injection attempt as recognised and demonstrated
  And the application shows how unsanitised input allowed authentication to be bypassed
  And the lesson feedback explains the vulnerable code path that was exploited

@attack
Scenario: Attacker attempts numeric SQL injection to retrieve all user records
  Given the user is on the numeric query lesson page
  When the attacker enters a payload that evaluates to a always-true numeric condition into the ID field
  And the attacker submits the lookup form
  Then the WebGoat lesson acknowledges the successful injection demonstration
  And the response reveals that all rows in the target table were returned
  And the lesson feedback identifies the lack of parameterised queries as the root cause

@attack
Scenario: Attacker attempts blind SQL injection using boolean-based inference
  Given the user is on the blind SQL injection lesson page
  When the attacker submits a query with a boolean true condition appended to a valid parameter
  And the attacker observes the application response indicating the condition is true
  And the attacker then submits a query with a boolean false condition appended to the same parameter
  Then the application responses differ between the true and false condition submissions
  And the WebGoat lesson confirms that data can be inferred through boolean response differences
  And the lesson feedback highlights that the absence of visible errors does not prevent data leakage
