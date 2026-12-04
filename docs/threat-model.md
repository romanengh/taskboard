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
| F1 | API client → TaskBoard API | HTTP requests (method, path, JSON body, headers) | Yes: Internet → runtime |
| F2 | TaskBoard API → API client | JSON responses containing tasks and error messages | Yes: runtime → Internet |
| F3 | TaskBoard API → Tasks DB | Tasks read, created, updated and deleted | No |
| F4 | TaskBoard API → Logs | Log lines (requests, errors) | No |
| F5 | Developer → GitHub repository | Code, tests and workflow files, through pushes and pull requests | No |
| F6 | GitHub repository → CI runner | Workflow definition and checked-out code | No |
| F7 | CI runner → GitHub repository | Status checks (lint, tests, coverage) that gate merges | No |
| F8 | CI runner → TaskBoard API | Deployment of the new version | Yes: delivery chain → runtime |

## 2. Threats

## 3. Accepted risks
