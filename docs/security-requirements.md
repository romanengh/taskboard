# TaskBoard security requirements

These requirements cover the five highest risks of the threat table in
[threat-model.md](threat-model.md) (section 2). Each one can be checked by someone who
did not write it, with a request, a test or a review of a given file.
References are to the OWASP Application Security Verification Standard (ASVS 5.0).

| Requirement | Threat | Risk | Status |
|-------------|--------|------|--------|
| [SR-1](#sr-1--every-tasks-request-is-authenticated) | T1 (spoofing) | 9 | Implemented (PR #9) |
| [SR-2](#sr-2--the-api-limits-how-many-tasks-a-client-can-create) | T2 (denial of service) | 9 | Planned |
| [SR-3](#sr-3--every-third-party-action-is-pinned-to-a-commit-sha) | T3 (tampering) | 6 | Implemented (PR #8) |
| [SR-4](#sr-4--a-caller-can-only-access-its-own-tasks) | T6 (elevation of privilege) | 6 | Planned |
| [SR-5](#sr-5--every-deletion-is-written-to-an-audit-log) | T7 (repudiation) | 6 | Planned |

## SR-1 · Every /tasks request is authenticated

- Threat: T1 (spoofing, risk 9)
- Requirement: The API rejects every request to `/tasks` that does not carry a valid API key
  in the `X-API-Key` header, with status 401. If no key is configured on the server
  (`TASKBOARD_API_KEY` missing or empty), the API rejects every request to `/tasks` with
  status 503. The key is compared in constant time and is never written in the code.
  `GET /health` stays public.
- ASVS 5.0: V6 Authentication
- Verified by: `tests/test_auth.py` (5 tests, run by the pipeline on every pull request)
- Abuse story: As an anonymous attacker, I send `GET /tasks` without any key so that I can
  read every task. Expected result: 401, no data.

## SR-2 · The API limits how many tasks a client can create

- Threat: T2 (denial of service, risk 9)
- Requirement: A client that sends more than 60 requests per minute to `/tasks` receives
  status 429 for the rest of that minute, and the API refuses to create a new task once
  1000 tasks are stored (status 507), so that the in-memory store cannot fill the server memory.
- ASVS 5.0: V2 Validation and Business Logic (anti-automation and limits)
- Verified by: not yet (planned for a later session, together with the persistent database)
- Abuse story: As a client with a valid key, I send `POST /tasks` in a loop so that the
  server runs out of memory and stops answering everyone. Expected result: 429 after
  60 requests in a minute, and no more than 1000 stored tasks.

## SR-3 · Every third-party action is pinned to a commit SHA

- Threat: T3 (tampering, risk 6)
- Requirement: Every `uses:` line in `.github/workflows/` references a third-party action
  by its full 40-character commit SHA, with the version in a comment, never by a tag or a
  branch (`@v6`, `@main`). The workflow token is read-only (`permissions: contents: read`).
- ASVS 5.0: V15 Secure Coding and Architecture (dependency management)
- Verified by: manual review of `.github/workflows/ci.yml` in every pull request that
  changes it; the command `grep -n "uses:" .github/workflows/*.yml` must only show SHAs
  (hardened in PR #8)
- Abuse story: As an attacker who took over a popular action, I move its `v6` tag to my
  own code so that it runs in the TaskBoard pipeline and alters the build. Expected result:
  the pipeline keeps running the reviewed commit, my new code never runs.

## SR-4 · A caller can only access its own tasks

- Threat: T6 (elevation of privilege, risk 6)
- Requirement: Each task stores the identity of the client that created it. A request to
  read, update or delete a task created by another client returns 404, as if the task did
  not exist, and `GET /tasks` only lists the caller's own tasks.
- ASVS 5.0: V8 Authorization
- Verified by: not yet (planned when user accounts replace the shared key)
- Abuse story: As a client with a valid key, I call `DELETE /tasks/1`, `/tasks/2`, ... so
  that I delete the tasks of every other client. Expected result: 404 for every task that
  is not mine, and the other clients' tasks are still there.

## SR-5 · Every deletion is written to an audit log

- Threat: T7 (repudiation, risk 6)
- Requirement: Every successful `DELETE /tasks/{task_id}` writes one log line with the
  date and time, the task id and the client identity, and never the API key or the task
  content. Failed attempts (401, 404) are logged the same way.
- ASVS 5.0: V16 Security Logging and Error Handling
- Verified by: not yet (planned for a later session); a test will capture the logs with
  pytest's `caplog` and check the line after a deletion
- Abuse story: As a user with a valid key, I delete a colleague's tasks so that I can later
  deny having done it. Expected result: the log shows the deletion with its time and task id.
