# University Session Enrollment API

REST API for enrolling university students in class sessions. It manages three tables: `students`, `sessions` and `assignments` (a student's enrollment in a session). Requests and responses use JSON.

An enrollment is only accepted if:

- The student exists and is active.
- The session has available capacity.
- The session does not overlap with another one the student is enrolled in.

## Badges

[![CircleCI](https://dl.circleci.com/status-badge/img/gh/Francojara23/fullstack-challenge-university-inventory/tree/main.svg?style=svg)](https://dl.circleci.com/status-badge/redirect/gh/Francojara23/fullstack-challenge-university-inventory/tree/main)
[![Coverage Status](https://coveralls.io/repos/github/Francojara23/fullstack-challenge-university-inventory/badge.svg?branch=main)](https://coveralls.io/github/Francojara23/fullstack-challenge-university-inventory?branch=main)

## Features

- Register, log in and get the authenticated student
- Get, update and delete your own student account
- List sessions that have not ended, and get one by id
- Create, update and delete sessions (administrator)
- Create, list, update and delete your own enrollments
- Automatic deactivation of sessions that have ended
- Automatic loading of the sessions in `scripts/sesiones.json`
- Automatic deployment to Heroku when the checks pass on `main`

## Pre-Requisites

- Docker with Docker Compose, usable without `sudo`
- Free ports: `8000` (API), `5435` (database) and `5436` (test database)
- Python 3.14, only to run the tests

## Env vars should be defined

**The scripts do not work without this step.** Before running them, create `.env` and `.env.test` in the `backend` folder and fill in their values. You can start from the examples, whose values work for running locally:

```bash
cp .env.example .env
cp .env.test.example .env.test
```

`run.sh` needs both files and `test.sh` only needs `.env.test`. If one is missing, the script stops with an error.

The `POSTGRES_*` values are only applied when the database is created: to change them later, first run `docker compose down -v`, which deletes the data.

| Variable | Description |
| --- | --- |
| `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` | Database credentials and name |
| `POSTGRES_HOST`, `POSTGRES_PORT` | Database address when running outside Docker. Docker Compose sets its own for the API |
| `JWT_SECRET_KEY` | Secret used to sign access tokens. Replace the example value outside local use |
| `JWT_ACCESS_TOKEN_EXPIRE_MINUTES` | Access token lifetime, in minutes |
| `ADMIN_API_KEY` | Key for the administrator endpoints. If empty, they reject every request |
| `DATABASE_URL` | Full database URL, used in Heroku. If set, it replaces the `POSTGRES_*` values and requires SSL. Leave it unset locally |

## How to run the APP

With Docker running and the [env files](#env-vars-should-be-defined) created, from the `backend` folder (on Windows, use Git Bash):

```bash
chmod 711 ./run.sh
./run.sh
```

The script builds the image, starts PostgreSQL, applies the migrations, loads the sessions and starts the API at http://localhost:8000. Loading the sessions again does not create duplicates.

To stop it, run `docker compose down`. Add `-v` to also delete the data.

## How to run the tests

With Docker running and [`.env.test`](#env-vars-should-be-defined) created, from the `backend` folder (on Windows, use Git Bash):

```bash
chmod 711 ./test.sh
./test.sh
```

The script creates the virtual environment if it is missing, installs the dependencies, starts the test database, runs the unit and integration tests, and prints the coverage report. It fails if coverage is below 80%.

The first run takes longer because it installs the dependencies. The test database keeps running afterwards; to stop it, run `docker compose stop postgres_test`.

## CI/CD and deployment

The API and its PostgreSQL database are deployed on Heroku. You can try it from [Swagger](https://university-inscription-api-e55daceaa19c.herokuapp.com/docs) without installing anything.

CircleCI runs the pipeline when a push changes `backend/` or the backend pipeline configuration:

1. **`backend-quality`**: Ruff lint and format checks.
2. **`backend-tests`**: unit and integration tests on PostgreSQL 17.4, with the coverage report sent to Coveralls.
3. **`backend-deploy`**: only on `main` and only if the two previous jobs pass. It pushes the `backend` folder to Heroku.

On each deployment, Heroku follows the `Procfile`: it applies the migrations and loads the sessions (`release`), then starts the API (`web`). If the `release` step fails, the previous version keeps running.

To deploy to another Heroku app with a PostgreSQL database, set these variables:

| Where | Variables |
| --- | --- |
| CircleCI context `heroku-production` | `HEROKU_APP_NAME`, `HEROKU_API_KEY` |
| Heroku config vars | `JWT_SECRET_KEY`, `JWT_ACCESS_TOKEN_EXPIRE_MINUTES`, `ADMIN_API_KEY`. `DATABASE_URL` is set by Heroku Postgres |

## Route

| | Local | Production |
| --- | --- | --- |
| Swagger | http://localhost:8000/docs | https://university-inscription-api-e55daceaa19c.herokuapp.com/docs |
| Health check | http://localhost:8000/health | https://university-inscription-api-e55daceaa19c.herokuapp.com/health |

| Method | Path | Access | Description |
| --- | --- | --- | --- |
| POST | `/auth/register` | Public | Register a student |
| POST | `/auth/login` | Public | Get an access token |
| GET | `/auth/me` | Student | Get the authenticated student |
| POST | `/students/` | Administrator | Create a student |
| GET, PATCH, DELETE | `/students/{student_id}` | Student | Get, update or delete your own account |
| GET | `/sessions/` | Student | List sessions that have not ended |
| GET | `/sessions/{session_id}` | Student | Get a session |
| POST | `/sessions/` | Administrator | Create a session |
| PATCH, DELETE | `/sessions/{session_id}` | Administrator | Update or delete a session |
| GET, POST | `/assignments/` | Student | List your enrollments or enroll in a session |
| GET, PATCH, DELETE | `/assignments/{assignment_id}` | Student | Get, change or cancel your enrollment |

- **Student** endpoints need the header `Authorization: Bearer <access_token>`, with the token returned by `/auth/login`.
- **Administrator** endpoints need the header `X-API-Key: <ADMIN_API_KEY>`.

In Swagger, set both with the **Authorize** button.

## Areas to improve

- **Roles and administrators**: administrative operations currently use a single shared API key. An administrator role with its own login could be created, so that administrators manage sessions and student registrations.
- **Registration approval**: anyone can currently register and use the system immediately. Registrations could stay pending until an administrator approves them.
- **Enrollments managed by administrators**: each student can currently only enroll themselves. An administrator could search for students and enroll them, move them to another session or cancel their enrollment.
- **Waiting list**: enrollments are rejected when a session is full. Students could join a waiting list and automatically take the first place that becomes available.
- **Audit log**: record who created, changed or cancelled each session and enrollment, and when. Cancelled enrollments are currently deleted without leaving any history.
- **Notifications**: email students when their registration is approved, their enrollment is confirmed or the schedule of a session changes.
- **Smoke testing**: automatically verify that the API and PostgreSQL respond after each deployment. `/health` currently only confirms that the API is running, so it would also need to check the database.
- **Branch protection**: prevent merges to `main` when the quality checks fail.
- **Monitoring**: track errors and performance in production.

## Errors to be fixed

- The sessions in `sesiones.json` have fixed dates. Once they have passed, `GET /sessions/` no longer returns them, so update the dates in the file or create new sessions

## Techs

- Python 3.14
- FastAPI 0.168
- SQLAlchemy 2.1 and Alembic 1.20
- PostgreSQL 17.4
- Pytest 9.2
- Ruff and mypy
- Docker
- CircleCI and Coveralls
- Heroku and Heroku Postgres

## Decisions made

- **Modules with layers**: each feature (`auth`, `students`, `sessions`, `assignments`) has its own folder. Routers handle HTTP, services hold the business rules and transactions, and repositories access the database, so each part can change separately.
- **FastAPI**: it validates requests from the type definitions and generates the Swagger documentation.
- **SQLAlchemy and Alembic**: the tables are created through versioned migrations, so every environment gets the same schema.
- **Row locks when enrolling**: the student and the session are locked during the operation, so simultaneous requests cannot exceed the capacity or create overlapping enrollments.
- **Soft delete**: deleted students and sessions are marked as inactive instead of being removed. Deleting a student also cancels their enrollments and frees their places.
- **Two types of access**: students use a JWT and can only operate on their own data. Administrator operations use an API key.
- **Tests on real PostgreSQL**: the integration tests go through the API with the real migrations, because locks and constraints depend on the database. Unit tests cover only the rules that do not need it.
- **Docker**: the database, migrations, initial data and API start with one script.
