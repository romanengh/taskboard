# TaskBoard threat model

## 1. Data flow diagram

```mermaid
flowchart LR
  subgraph internet [Internet, untrusted]
    client[API client]
  end
  subgraph runtime [TaskBoard runtime]
    api([TaskBoard API])
    db[(Tasks DB)]
    logs[(Logs)]
  end
  subgraph delivery [Delivery chain]
    dev[Developer]
    repo[(GitHub repository)]
    runner([CI runner - GitHub Actions])
  end

  client -->|F1 HTTPS JSON requests| api
  api -->|F2 JSON responses with tasks| client
  api -->|F3 read and write tasks| db
  api -->|F4 log lines| logs
  dev -->|F5 git push: code and workflow| repo
  repo -->|F6 workflow and code checkout| runner
  runner -->|F7 check results| repo
  runner -->|F8 deployment| api
```

| Flow | From → To | What moves | Crosses a boundary? |
| ---- | --------- | ---------- | ------------------- |
| F1 | API client → TaskBoard API | HTTP requests (method, path, JSON body, `X-API-Key` header) | Yes: Internet → runtime |
| F2 | TaskBoard API → API client | JSON responses containing tasks and error messages | Yes: runtime → Internet |
| F3 | TaskBoard API → Tasks DB | Tasks read, created, updated and deleted | No |
| F4 | TaskBoard API → Logs | Log lines (requests, errors) | No |
| F5 | Developer → GitHub repository | Code, tests and workflow files, through pushes and pull requests | No |
| F6 | GitHub repository → CI runner | Workflow definition and checked-out code | No |
| F7 | CI runner → GitHub repository | Status checks (lint, tests, coverage) that gate merges | No |
| F8 | CI runner → TaskBoard API | Deployment of the new version | Yes: delivery chain → runtime |

## 2. Threats

Scale: L = likelihood (1 to 3), I = impact (1 to 3), Risk = L × I. Sorted by risk, highest first.
Elements and flows refer to the data flow diagram in section 1.

| ID | Element | STRIDE | Threat | L | I | Risk | Response |
|----|---------|--------|--------|---|---|------|----------|
| T1 | F1 Client → API | S | Anyone on the Internet can call every `/tasks` endpoint because there is no authentication, so they can read, change or delete all tasks. | 3 | 3 | 9 | Mitigate: [SR-1](security-requirements.md#sr-1--every-tasks-request-is-authenticated), API key checked on every `/tasks` request, fail closed (PR #9) |
| T2 | TaskBoard API | D | A client creates tasks in a loop until the in-memory store fills the server memory, because there is no rate limit and no cap on the number of tasks, and the service goes down for everyone. | 3 | 3 | 9 | Mitigate: [SR-2](security-requirements.md#sr-2--the-api-limits-how-many-tasks-a-client-can-create) (planned, later session): rate limiting and a maximum number of stored tasks |
| T3 | CI runner (F6 workflow checkout) | T | An attacker who compromises a third-party action referenced by a mutable tag (`@v6`) runs their own code on our runner and can alter the build or read what the job can read. | 2 | 3 | 6 | Mitigate: [SR-3](security-requirements.md#sr-3--every-third-party-action-is-pinned-to-a-commit-sha), every action pinned to a full commit SHA (hardened workflow, PR #8) |
| T4 | GitHub repository | I | A developer commits a real secret (`SECRET_KEY`, database password, API key) and anyone who can read the repository can use it. | 2 | 3 | 6 | Mitigate: `.env` ignored by `.gitignore`, placeholders only in `.env.example`, fake key in the tests; secret scanning (gitleaks) planned |
| T5 | F6 Repository → CI runner (dependencies) | T | A malicious or vulnerable new release of an unpinned dependency in `requirements.txt` is installed by the pipeline and ends up in the delivered application. | 2 | 3 | 6 | Mitigate (planned): pin versions and run `pip-audit` in CI |
| T6 | TaskBoard API | E | Any caller who can reach the API can read, modify or delete every task, because tasks have no owner and nothing checks who may touch which task. | 3 | 2 | 6 | Mitigate: [SR-4](security-requirements.md#sr-4--a-caller-can-only-access-its-own-tasks) (planned, when users are added): owner on each task and an ownership check on every access |
| T7 | Logs | R | When a task is deleted nothing is recorded (who, which task, when), so nobody can investigate afterwards or prove who did it. | 3 | 2 | 6 | Mitigate: [SR-5](security-requirements.md#sr-5--every-deletion-is-written-to-an-audit-log) (planned): one audit log line per deletion with task id and time, never the key |
| T8 | Tasks DB | D | All tasks live in memory only, so a crash or a redeployment (F8) erases every task. | 3 | 2 | 6 | Mitigate (planned, later session): persistent database |
| T9 | F1 Client → API (request body) | D | A client sends a very large JSON body (for example 10 MB) that the server reads before rejecting it, which slows or exhausts the service. | 2 | 2 | 4 | Mitigate: field limits already in place (title 200, description 2000, tested); add a body size limit at the proxy (deployment session) |
| T10 | Logs | I | Log lines contain the `X-API-Key` header or free-text task descriptions, and anyone with access to the logs reads them. | 2 | 2 | 4 | Mitigate: log only task ids and status codes, never headers or bodies |
| T11 | API client | R | A key holder denies having deleted tasks: all clients share one API key, so no action can be attributed to a person. | 2 | 2 | 4 | Accept: see section 3 |
| T12 | Developer | S | An attacker with stolen GitHub credentials pushes code as a team member. | 1 | 3 | 3 | Mitigate: `protect-main` ruleset (pull request and one approval from the partner), two-factor authentication on accounts |
| T13 | F8 Deployment | T | The deployment step from the runner ships a build that was not reviewed or was tampered with, because the runner holds the deploy rights. | 1 | 3 | 3 | Mitigate (planned, deployment session): deploy only from `main` after required checks, deploy credentials in a protected environment |
| T14 | GitHub repository (F5) | T | A collaborator pushes or force-pushes straight to `main`, skipping review and the pipeline, and changes the code or the workflow. | 1 | 3 | 3 | Mitigate: `protect-main` ruleset (no direct push, no force push, pull request required; direct push rejected at checkpoint 0) |
| T15 | CI runner | E | A malicious or compromised step uses a `GITHUB_TOKEN` that has write permissions to push code or change the repository. | 1 | 3 | 3 | Mitigate: `permissions: contents: read` and `persist-credentials: false` (PR #8) |
| T16 | F2 API → Client | I | `/docs` and `/openapi.json` are public, so anyone can read the full list of endpoints and fields. | 3 | 1 | 3 | Accept: see section 3 |
| T17 | CI runner | D | A stuck job or a flood of pull requests burns the runner minutes and blocks the pipeline for the team. | 2 | 1 | 2 | Mitigate: `timeout-minutes` on every job and `concurrency` with `cancel-in-progress` (PR #8) |

## 3. Accepted risks

- **T11 (risk 4):** the API has no user accounts yet, one shared key is enough for a first version and the data is only task titles. We look at it again when users and accounts are added, where each action must be tied to a user.
- **T16 (risk 3):** the documentation only describes the API and exposes no data; it also helps legitimate clients. We look at it again before the first deployment (session 5): disable `/docs` in production if the API is public.

## 4. Review

**1. Does the diagram still match the code on `main`, now that the API needs a key?**
Yes, after PR #9. Flow F1 now says that the requests carry an `X-API-Key` header. `GET /health` stays public and is not drawn separately, because it carries no task data.

**2. Did we cover every STRIDE letter, and every element at least once?**
Yes. S: T1, T12. T: T3, T5, T13, T14. R: T7, T11. I: T4, T10, T16. D: T2, T8, T9, T17. E: T6, T15. Every element has at least one threat: client (T11), API (T2, T6), Tasks DB (T8), Logs (T7, T10), developer (T12), GitHub repository (T4, T14), CI runner (T3, T15, T17).

**3. Is every threat with a risk of 6 or more mitigated, planned or accepted with a reason?**
Yes. The eight threats at 6 or more are all mitigated or planned: T1 and T3 are done (PR #9 and PR #8), T4 has controls in place with secret scanning planned, T2, T5, T6, T7 and T8 are planned. None of them is accepted. The two accepted risks (T11, T16) are below 6 and have a reason and a date to look at them again.

**4. Is at least one mitigation verified by a test that runs in CI?**
Yes. SR-1 is verified by the five tests of `tests/test_auth.py`, which run on Python 3.11, 3.12 and 3.13 on every pull request. In PR #9, a temporary fail-open commit turned the pipeline red (test 5 failed with `assert 200 == 503`), and the revert turned it green again.

**5. What would make us update this model? (two triggers)**
- Adding users and accounts: T6 and T11 change, and SR-4 and SR-5 can then use a real identity instead of a shared key.
- Adding a deployment step (session 5): T13 becomes real, T16 (`/docs` in production) and T9 (body size limit at the proxy) must be decided.

**6. Which threat did your partner find that we had missed?**
- Aymen: while reviewing the diagram (PR #7), I noticed two things that were missing: the branch was behind `main` and its checks were red because of it, and flow F1 had to mention the `X-API-Key` header once the API key was in place. Both are fixed.
- Romane: While reviewing the threat table (PR #7), I found a threat was missing: the API key travels in the `X-API-Key` header of every request (F1), so anyone on the same network can read it if the API is served over plain HTTP, then use it to read, change or delete every task. Nothing enforces HTTPS today. This is an information disclosure threat on F1, to be mitigated in the deployment session by serving the API only over HTTPS.
