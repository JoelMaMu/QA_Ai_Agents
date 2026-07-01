Feature: Insecure Direct Object References (IDOR)
  As part of verifying the security controls in WebGoat's IDOR module,
  these scenarios confirm that the application enforces proper access
  control when object references are used to retrieve or modify resources.
  Under OWASP A01:2021 - Broken Access Control, the application must ensure
  that only authorised users can access or manipulate their own data objects,
  and that attempts to reference another user's objects are denied or
  sanitised appropriately.

Background:
  Given the user is authenticated as a regular WebGoat user
  And the user has navigated to the Insecure Direct Object References module

Scenario: @nominal Authenticated user views their own profile data
  Given the user has a valid profile associated with their account
  When the user requests to view their own profile using their assigned reference identifier
  Then the application returns the profile data belonging to that user
  And no data belonging to another user is included in the response

Scenario: @nominal Authenticated user updates their own profile information
  Given the user has a valid profile associated with their account
  When the user submits updated information for their own profile using their assigned reference identifier
  Then the application accepts the update
  And the profile reflects the newly submitted information
  And no other user's profile is affected

Scenario: @edge-case User attempts to access a profile using a non-existent reference identifier
  Given there is no profile associated with the reference identifier "999999"
  When the user requests to view a profile using the reference identifier "999999"
  Then the application returns an appropriate error or empty response
  And no sensitive data from any user is disclosed in the response

Scenario: @edge-case User submits a malformed or empty reference identifier
  Given the user is on the profile retrieval page
  When the user submits a request with a blank or malformed reference identifier
  Then the application rejects the request with an informative error message
  And the application does not expose any internal object structure or stack trace

Scenario: @attack Authenticated user manipulates the reference identifier to access another user's profile
  Given the user knows their own assigned reference identifier
  And there exists at least one other user with a different reference identifier in the system
  When the user manually modifies the reference identifier in the request to match another user's identifier
  Then the application denies the request with an access control error
  And the response does not contain any profile data belonging to the other user

Scenario: @attack Authenticated user attempts to modify another user's profile by tampering with the object reference
  Given the user knows their own assigned reference identifier
  And there exists at least one other user with a different reference identifier in the system
  When the user submits a profile update request with the reference identifier replaced by another user's identifier
  Then the application rejects the update with an authorisation error
  And the other user's profile data remains unchanged
