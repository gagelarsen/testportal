# Recording test results with Claude

These instructions are for testers and for the Claude session (or any script) that records results in TestPortal for them. Claude can read this page itself: give it this page's address and ask it to follow the instructions.

Anyone can read TestPortal. Creating, changing or deleting anything needs your personal API token.

## 1. Get your API token

1. Log in to TestPortal at {{BASE_URL}}/accounts/login/.
2. Open **API token** in the sidebar ({{BASE_URL}}/api-token/).
3. Choose **Create token** and copy the key.

Your token acts as you. Results created with it are recorded under your name unless the request names a colleague (section 4).

## 2. Keep the token secret

- Store it in an environment variable, not in a file in a repository.
- Never paste it into a chat with Claude, a commit, a ticket or a shared document.
- If it leaks, open the API token page and choose **Regenerate token**. The old key stops working at once.

Set the variable in the terminal before you start Claude, so every command Claude runs can read it. In bash or Git Bash:

```bash
export TESTPORTAL_TOKEN='paste-your-key-here'
```

In PowerShell:

```powershell
$env:TESTPORTAL_TOKEN = 'paste-your-key-here'
```

The examples below are bash. Claude Code runs its commands in bash, which on Windows is Git Bash, so they work as written. Don't run them in PowerShell itself: there `$TESTPORTAL_TOKEN` is empty and the `\` line breaks fail.

Every request that changes data sends this header:

```text
Authorization: Token $TESTPORTAL_TOKEN
```

## 3. Find what you need

Find a suite by name. The response's `test_cases` lists the ids of the suite's test cases. Open `{{BASE_URL}}/api/test-cases/<id>/` to see a test case's name and `test_case_id`.

```bash
curl -s "{{BASE_URL}}/api/suites/?name=SMS-Dev"
```

Find an existing result for a test case on a date (dates are `YYYY-MM-DD`):

```bash
curl -s "{{BASE_URL}}/api/test-results/?test_case=123&result_date=2026-12-03"
```

List a suite's results on a date:

```bash
curl -s "{{BASE_URL}}/api/test-results/?suite=SMS-Dev&result_date=2026-12-03"
```

Only `test_case`, `result_date` and `suite` filter results, and only `name` filters suites. Any other query parameter, a filter sent twice, or a filter sent with an empty value gets 400 with a message naming it. Fix the request rather than dropping the filter.

A filter that matches nothing returns an empty list `[]`, not 404. If you expected rows, check the suite name or date. A `test_case` id that doesn't exist gets 400.

## 4. Record a result

Create a result. Always send `result_date`. Leave `user` out to record the result under your name, or send a colleague's user id to record it for them. Their id is the `user` value on any result they recorded.

```bash
curl -s -X POST "{{BASE_URL}}/api/test-results/" \
  -H "Authorization: Token $TESTPORTAL_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"test_case": 123, "result_date": "2026-12-03", "result": "fail", "note": "Crashes on save", "bug_id": "4567"}'
```

`result` is one of: `pass`, `fail`, `false-negative`, `issue`, `skipped`, `under-construction`, `in-documentation`.

A test case has at most one result per date. If one already exists, the create fails with 400 and a message that `result_date` and `test_case` must make a unique set. Find the existing result's id (section 3) and update it instead.

Update a result. Send only the fields that change. The user stays the same unless you send `user`.

```bash
curl -s -X PATCH "{{BASE_URL}}/api/test-results/987/" \
  -H "Authorization: Token $TESTPORTAL_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"result": "pass", "note": "Fixed in build 42"}'
```

## 5. Upload a results file

Upload a TestComplete results XML file for one suite and date. The suite is given by its id. Results are recorded under your name.

```bash
curl -s -X POST "{{BASE_URL}}/api/upload/test-results/7/" \
  -H "Authorization: Token $TESTPORTAL_TOKEN" \
  -F "upload-results-date=2026-12-03" \
  -F "results_file=@results.xml"
```

The response lists `missing_results` (suite test cases the file had no result for) and `missing_cases` (names in the file that aren't in the suite).

## 6. Copy a result to the latest date

Copy an older result onto the same test case's most recent result:

```bash
curl -s -X POST "{{BASE_URL}}/api/copy-result-to-latest/987/" \
  -H "Authorization: Token $TESTPORTAL_TOKEN"
```

## Things not to do

- Don't call the category or subcategory endpoints. They are limited to category managers and are being reworked.
- Don't delete results or test cases through the API unless the tester asked for exactly that.

## What the error codes mean

- **400 Bad Request:** a value is missing or invalid. The response body says which. Fix the request and retry.
- **401 Unauthorized:** the token is missing, mistyped or regenerated. Check `TESTPORTAL_TOKEN`, or get the current key from the API token page.
- **403 Forbidden:** your account isn't allowed to do this, such as changing categories. Ask a TestPortal admin.
- **404 Not Found:** nothing has the id in the URL path. Look it up again (section 3).
- **405 Method Not Allowed:** wrong HTTP method, such as GET on an endpoint that only takes POST. Use the method shown above.
- **415 Unsupported Media Type:** the endpoint takes form fields or a file, not a JSON body. Send the fields with `-F` as shown above.
- **409 Conflict:** a results file upload would duplicate results that already exist for that date. Update those results instead, or ask the tester whether to delete that day's results first.
- **418:** returned when copying a result to latest and the result is already the latest one. Nothing was changed.
