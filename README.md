# TaskBoard

![CI](https://github.com/romanengh/taskboard/actions/workflows/ci.yml/badge.svg)

TaskBoard is a small task management REST API built with FastAPI. It lets a client
create, list, read, update and delete tasks (CRUD). Version 0.1 stores tasks in
memory; a database will be added in a later version.

This repository is the base of the DevSecOps course labs (ESIEE Paris).

## Requirements

- Python 3.11 or newer (`python --version`)
- Git

## Installation

```bash
git clone https://github.com/romanengh/taskboard.git
cd taskboard
python -m venv .venv
```

Activate the virtual environment:

```bash
# Windows (PowerShell)
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate
```

Install the dependencies:

```bash
pip install -r requirements.txt
```

## Run

```bash
uvicorn app.main:app --reload
```

The API is then available at http://127.0.0.1:8000. The interactive
documentation (Swagger UI) is at http://127.0.0.1:8000/docs.

### Endpoints

| Method | Path               | Description                      | Success code |
| ------ | ------------------ | -------------------------------- | ------------ |
| POST   | `/tasks`           | Create a task                    | 201          |
| GET    | `/tasks`           | List all tasks                   | 200          |
| GET    | `/tasks/{task_id}` | Get one task                     | 200          |
| PATCH  | `/tasks/{task_id}` | Update only the fields sent      | 200          |
| DELETE | `/tasks/{task_id}` | Delete a task                    | 204          |
| GET    | `/health`          | Check that the API is running    | 200          |

### Validation rules

Invalid input is rejected with `422 Unprocessable Entity` before any change is made.

| Field / input    | Rule                                                                     |
| ---------------- | ------------------------------------------------------------------------ |
| `title`          | Required on create, 1 to 200 characters after trimming spaces (`"   "` is rejected). Cannot be `null` on PATCH. |
| `description`    | Optional, at most 2000 characters. May be `null`.                        |
| `status`         | One of `todo`, `in_progress`, `done`. Defaults to `todo`. Cannot be `null` on PATCH. |
| Unknown fields   | Rejected (for example `id`: the server assigns IDs, the client cannot).  |
| `task_id` (path) | Must be an integer ≥ 1, otherwise `422`. A valid but unknown ID returns `404 Task not found`. |

Leading and trailing spaces are removed from text fields. On PATCH, omitted fields
keep their current value.

## Tests

```bash
pytest -v
```

## Environment variables

The variables the application needs are documented in `.env.example`, with
placeholder values only. To configure your local environment:

```bash
# Windows (PowerShell)
copy .env.example .env

# macOS / Linux
cp .env.example .env
```

Then put your own values in `.env`. **Never commit `.env`**: it is listed in
`.gitignore` because it may contain real secrets.

| Variable       | Description                          |
| -------------- | ------------------------------------ |
| `APP_ENV`      | Environment name (`development`, …)  |
| `LOG_LEVEL`    | Logging level (`info`, `debug`, …)   |
| `DATABASE_URL` | Database connection string           |
| `SECRET_KEY`   | Secret key used by the application   |

## Project structure

```
taskboard/
├── app/
│   ├── __init__.py
│   ├── main.py          # FastAPI application and /health endpoint
│   ├── schemas.py       # Pydantic models (Task, TaskCreate, TaskUpdate)
│   └── routers/
│       ├── __init__.py
│       └── tasks.py     # /tasks CRUD endpoints
├── tests/
│   ├── __init__.py
│   ├── conftest.py      # Shared fixtures (test client, storage reset)
│   └── test_tasks.py    # Validation and CRUD tests
├── docs/
├── .gitignore
├── .env.example
├── README.md
└── requirements.txt
```
