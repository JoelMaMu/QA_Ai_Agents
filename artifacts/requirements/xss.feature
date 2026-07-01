Feature: Cross-Site Scripting (XSS) Prevention
  This feature verifies the security controls and behaviors related to
  Cross-Site Scripting (XSS) vulnerabilities as taught in the WebGoat XSS
  module. XSS falls under OWASP A03:2021 - Injection and encompasses
  reflected, stored, and DOM-based attack vectors. The goal is to confirm
  that the application correctly handles both legitimate user input and
  malicious script injection attempts, ensuring that unsanitized user-
  controlled data is never executed as code in the browser context.

Background:
  Given the user is authenticated to WebGoat with valid credentials
  And the user has navigated to the Cross-Site Scripting module

Scenario: Nominal - Submitting safe text input in a reflected XSS lesson
  Given the user is on the reflected XSS lesson page
  When the user enters a plain alphanumeric search term into the input field
  And the user submits the form
  Then the application should display the submitted term back to the user
  And the response should not execute any scripts in the browser
  And the lesson should indicate that the input was handled safely

Scenario: Nominal - Submitting a comment with plain text in the stored XSS lesson
  Given the user is on the stored XSS lesson page
  When the user enters a plain text comment containing only letters and spaces
  And the user submits the comment
  Then the comment should be saved and displayed on the page
  And the displayed comment should appear as literal text without any script execution
  And other users viewing the page should see the comment rendered as plain text

Scenario: Nominal - Interacting with a DOM-based XSS lesson using safe input
  Given the user is on the DOM-based XSS lesson page
  When the user provides a benign value through the page interface
  And the application processes the value via client-side DOM manipulation
  Then the output should be rendered as text content only
  And no script execution should occur in the browser DOM

Scenario: @edge-case - Submitting an empty input field in the reflected XSS lesson
  Given the user is on the reflected XSS lesson page
  When the user clears the input field leaving it blank
  And the user submits the form
  Then the application should respond gracefully without errors
  And the page should not expose any unhandled exception or stack trace
  And no script content should be reflected in the response

Scenario: @edge-case - Submitting an unusually long string in the stored XSS lesson
  Given the user is on the stored XSS lesson page
  When the user enters a comment consisting of a very large number of repeated safe characters
  And the user submits the comment
  Then the application should either accept and safely truncate the input or return a validation error
  And the response should not crash the page or expose internal error details
  And no partial script fragment should appear in the rendered output

Scenario: @edge-case - Submitting HTML-encoded characters as input in the reflected XSS lesson
  Given the user is on the reflected XSS lesson page
  When the user enters input containing HTML entity sequences such as ampersand-encoded angle brackets
  And the user submits the form
  Then the application should treat the encoded characters as literal text
  And the response should render the entities as visible characters rather than interpreting them as markup
  And no unintended HTML structure should appear in the page output

Scenario: @attack - Attempting a reflected XSS injection via the search input field
  Given the user is on the reflected XSS lesson page
  When the user enters a script tag payload containing an alert call into the input field
  And the user submits the form
  Then the application should not execute the injected script in the browser
  And the script payload should either be escaped, stripped, or rejected before being reflected in the response
  And the lesson feedback should indicate that the injection attempt was detected or neutralized

Scenario: @attack - Attempting a stored XSS injection via the comment submission form
  Given the user is on the stored XSS lesson page
  When the user submits a comment containing an image tag with an invalid source and an onerror event handler script
  And the comment is stored by the application
  And the user navigates back to the page to view stored comments
  Then the injected event handler should not execute in the browser
  And the stored content should be rendered as escaped text rather than active HTML
  And no unauthorized script behavior should be triggered for any user viewing the comments

Scenario: @attack - Attempting a DOM-based XSS injection through a URL fragment or client-side parameter
  Given the user is on the DOM-based XSS lesson page
  When the user manipulates a client-side input source with a payload that attempts to inject a script element into the DOM
  And the page processes the manipulated input using JavaScript
  Then the injected payload should not be written to the DOM as executable script
  And the application should sanitize or encode the value before inserting it into the document
  And the lesson should demonstrate the correct mitigation technique for DOM-based XSS
