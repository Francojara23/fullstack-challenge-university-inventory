# University Session Enrollment Frontend

Web application where university students register, log in and enroll in class sessions. It uses the [backend API](../backend/README.md) of this repository.

**Try it without installing anything:** https://university-inscription-frontend.vercel.app. There are no default users: create an account at [`/register`](https://university-inscription-frontend.vercel.app/register).

## Badges

[![CircleCI](https://dl.circleci.com/status-badge/img/gh/Francojara23/fullstack-challenge-university-inventory/tree/main.svg?style=svg)](https://dl.circleci.com/status-badge/redirect/gh/Francojara23/fullstack-challenge-university-inventory/tree/main)

## Features

- Register, log in and log out
- Pick a date in the calendar and see only the sessions you can enroll in: with capacity, not enrolled yet and without schedule conflicts
- See a session's details and enroll
- List your enrollments, change them to another session or cancel them
- Responsive design
- Automatic deployment to Vercel when the checks pass on `main`

## Pre-Requisites

- Docker with Docker Compose, usable without `sudo`
- Free port: `3000`
- The backend running locally. See [how to run it](../backend/README.md#how-to-run-the-app)
- Node.js 22.13 or later, only to run the tests or the development server

## How to run the APP

With Docker and the backend running, from the `frontend` folder (on Windows, use Git Bash):

```bash
chmod 711 ./run.sh
./run.sh
```

The script builds the image, starts the application at http://localhost:3000 and warns if the API does not respond. To stop it, run `docker compose down`.

### Development server

It reloads the application when the code changes, at http://localhost:5173:

```bash
npm ci
npm run dev
```

## How to run the tests

From the `frontend` folder (on Windows, use Git Bash). Neither Docker nor the backend is needed:

```bash
chmod 711 ./test.sh
./test.sh
```

The script installs the dependencies if they changed, runs the unit and integration tests, and prints the coverage report. It fails if line, statement or function coverage is below 85%. The generated shadcn components and the entry point are not measured.

## Env vars

They are optional: the default values work for running locally.

| Variable | Used by | Description |
| --- | --- | --- |
| `API_URL` | Docker | API address, without a trailing slash. By default `http://host.docker.internal:8000`, the backend on the same machine |
| `VITE_API_BASE_URL` | `npm run dev` and `npm run build` | Address the browser sends the requests to. By default `/api` |

To change them, create a `.env` file in the `frontend` folder. There is an example in `.env.example`.

## Connection with the API

The browser always calls `/api` on the application's own address, and the server forwards the request to the backend. This way, the backend does not need CORS.

| Environment | Forwarded by | Backend |
| --- | --- | --- |
| Development | Vite ([`vite.config.ts`](vite.config.ts)) | http://127.0.0.1:8000 |
| Docker | nginx ([`nginx.conf.template`](nginx.conf.template)) | `API_URL` |
| Production | Vercel ([`vercel.json`](vercel.json)) | https://university-inscription-api-e55daceaa19c.herokuapp.com |

## CI/CD and deployment

CircleCI runs the pipeline when a push changes `frontend/` or the frontend pipeline configuration:

1. **`frontend-quality`**: ESLint, type checks and build.
2. **`frontend-tests`**: unit and integration tests. The results and the coverage report are available in CircleCI.
3. **`frontend-deploy`**: only on `main` and only if the two previous jobs pass. It deploys to Vercel.

Vercel's own automatic deployment is disabled on `main`, so a version that fails the checks is never published. If a deployment fails, the previous version keeps running. Other branches get a preview, which uses the production API.

To deploy to another Vercel project:

1. Set `frontend` as the project's **Root Directory**.
2. Change the backend address in [`vercel.json`](vercel.json).
3. Create the CircleCI context `vercel-production` with these variables:

| Variable | Description |
| --- | --- |
| `VERCEL_TOKEN` | Access token of the Vercel account. Deployments fail once it expires |
| `VERCEL_ORG_ID` | Team ID, in the team settings |
| `VERCEL_PROJECT_ID` | Project ID, in the project settings |

## Route

| Path | Access | Description |
| --- | --- | --- |
| `/login` | Public | Log in |
| `/register` | Public | Create an account |
| `/dashboard` | Student | Your enrollments: list, change and cancel |
| `/assignments` | Student | Calendar and sessions available for enrollment |

Without a session, the student routes redirect to `/login`.

## Structure

| Folder | Content |
| --- | --- |
| `src/pages`, `src/layouts` | Screens and their common layout |
| `src/features` | One folder per domain (`auth`, `sessions`, `assignments`) with its API calls, types, hooks and components |
| `src/components` | `ui`: generated shadcn components. `shared`: the application's own |
| `src/lib` | HTTP client, token storage and query client |
| `src/test` | Test setup and simulated API. Each test file is next to the code it covers |

## Areas to improve

- **End-to-end tests**: the integration tests simulate the API. Some tests against the real backend would detect contract changes between both.
- **Test environment**: previews use the production API. A separate backend would avoid mixing test data with real data.
- **Bundle size**: load each page on demand to reduce the initial download.
- **Student account**: the API already allows updating and deleting the student's account, but there is no screen for it.
- **Monitoring**: track browser errors in production.

## Techs

- React 19 and TypeScript 6
- Vite 8
- React Router 7
- TanStack Query 5 and axios
- React Hook Form and Zod
- Tailwind CSS 4 and shadcn
- Vitest, Testing Library and MSW
- Docker and nginx
- CircleCI and Vercel

## Decisions made

- **One folder per domain**: it matches the backend modules, so each feature can change separately.
- **TanStack Query**: it caches the API data and refreshes sessions and enrollments after every change, even a rejected one, because a rejection means the displayed capacity is outdated.
- **Rules checked on both sides**: the application only offers valid sessions to help the student, but the backend is the one that enforces the rules.
- **Token in `sessionStorage`**: the session survives a page reload and ends when the tab is closed or the API answers 401.
- **One cache per login**: data from one student is never shown to the next one in the same tab.
- **University time zone**: schedules are always shown in Buenos Aires time. A session that ends after midnight stays on the day it starts.
- **Tests from the user's point of view**: most tests render the whole application and use it as a student would. Unit tests cover the rules that do not need the interface.
