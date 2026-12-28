# University Session Enrollment Frontend

Web application where students register, log in and enroll in class sessions. It uses the API in the [`backend`](../backend/README.md) folder.

## Features

- Register and log in
- See the sessions you are enrolled in, change them for another one or cancel them
- Pick a date and see the sessions you can enroll in: with capacity, not enrolled yet and without schedule conflicts
- See a session's details and enroll

## Pre-Requisites

- Node.js 22.12 or later
- The backend running at http://127.0.0.1:8000. See [how to run it](../backend/README.md#how-to-run-the-app)

## How to run the APP

From the `frontend` folder:

```bash
npm ci
npm run dev
```

Open http://localhost:5173. There are no default users: create an account at `/register`.

## Env vars

They are optional. To change them, copy `.env.example` to `.env`.

| Variable | Description |
| --- | --- |
| `VITE_API_BASE_URL` | API address. By default `/api`, which the development server forwards to `http://127.0.0.1:8000` |

The backend does not enable CORS, so the browser must reach the API from the same origin as the application, as the default value does.

## Scripts

| Command | Description |
| --- | --- |
| `npm run dev` | Start the development server |
| `npm run lint` | Run ESLint |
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

React 19, TypeScript, Vite, React Router, TanStack Query, axios, React Hook Form, Zod, Tailwind CSS and shadcn.
