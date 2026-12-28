# University Session Enrollment Frontend

Web application where students register, log in and enroll in class sessions. It uses the API in the [`backend`](../backend/README.md) folder.

## Features

- Register and log in
- See the sessions you are enrolled in, change them for another one or cancel them
- Pick a date and see the sessions you can enroll in: with capacity, not enrolled yet and without schedule conflicts
- See a session's details and enroll

## Pre-Requisites

- Docker with Docker Compose
- Node.js 22.13 or later, only to run the tests or to run the application without Docker
- The backend running at http://127.0.0.1:8000. See [how to run it](../backend/README.md#how-to-run-the-app)

## How to run the APP

With Docker running, from the `frontend` folder (on Windows, use Git Bash):

```bash
chmod 711 ./run.sh
./run.sh
```

The script builds the image, starts the application at http://localhost:3000 and warns if the API does not respond. To stop it, run `docker compose down`.

Without Docker, for development:

```bash
npm ci
npm run dev
```

Open http://localhost:5173.

There are no default users: create an account at `/register`.

## How to run the tests

With Node.js, from the `frontend` folder (on Windows, use Git Bash):

```bash
chmod 711 ./test.sh
./test.sh
```

The script installs the dependencies if needed, runs the tests and prints the coverage report. It does not need the backend: the integration tests render the application and simulate the API with MSW. It fails if line, statement or function coverage is below 85%. Generated shadcn components are not measured.

## Env vars

They are optional. To change them, copy `.env.example` to `.env`.

| Variable | Description |
| --- | --- |
| `VITE_API_BASE_URL` | API address. By default `/api`, which the development server forwards to `http://127.0.0.1:8000` |
| `API_URL` | Only with Docker: API address that nginx forwards `/api` to, without a trailing slash. By default `http://host.docker.internal:8000`, the backend on the same machine |

The backend does not enable CORS, so the browser must reach the API from the same origin as the application, as the default value does.

## CI/CD and deployment

The application is deployed on Vercel: https://university-inscription-frontend.vercel.app

CircleCI runs the pipeline when a push changes `frontend/` or the frontend pipeline configuration:

1. **`frontend-quality`**: ESLint, type checks and build.
2. **`frontend-tests`**: unit and integration tests with the coverage report.
3. **`frontend-deploy`**: only on `main` and only if the two previous jobs pass. It deploys to Vercel.

Vercel's automatic deployment is disabled on `main`, so a version that fails the checks is not published. The other branches still get a preview.

To deploy to another Vercel project, set `frontend` as its **Root Directory** and create these variables in the CircleCI context `vercel-production`: `VERCEL_TOKEN`, `VERCEL_ORG_ID` and `VERCEL_PROJECT_ID`.

[`vercel.json`](vercel.json) forwards `/api` to the backend on Heroku, so the browser stays on the same origin, and sends the other routes to React Router. To use another backend, change its address in that file.

## Scripts

| Command | Description |
| --- | --- |
| `npm run dev` | Start the development server |
| `npm run lint` | Run ESLint |
| `npm run test` | Run the tests |
| `npm run test:coverage` | Run the tests with the coverage report |
| `npm run build` | Check types and build to `dist` |

## Routes

| Path | Access | Description |
| --- | --- | --- |
| `/login` | Public | Log in |
| `/register` | Public | Create an account |
| `/dashboard` | Student | Your enrollments: list, change and cancel |
| `/assignments` | Student | Calendar and sessions available for enrollment |

## Structure

- `src/pages`, `src/layouts`: screens and their common layout.
- `src/features`: one folder per domain (`auth`, `sessions`, `assignments`) with its API calls, types and hooks.
- `src/components/ui`: shadcn components. `src/components/shared`: the application's own.
- `src/lib`: HTTP client, token storage and query client.

## Decisions made

- **TanStack Query**: it caches the API data and refreshes sessions and enrollments after enrolling.
- **One cache per login**: data from one student is never shown to the next one in the same tab.
- **Token in `sessionStorage`**: the session survives a page reload and ends when the tab is closed or the API answers 401.
- **University time zone**: schedules are always shown in Buenos Aires time. A session that ends after midnight stays on the day it starts.

## Techs

React 19, TypeScript, Vite, React Router, TanStack Query, axios, React Hook Form, Zod, Tailwind CSS, shadcn, Vitest, Testing Library, MSW, Docker and nginx.
