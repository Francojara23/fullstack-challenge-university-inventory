import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { MemoryRouter } from "react-router";
import { describe, expect, it } from "vitest";
import { AuthProvider } from "@/features/auth/AuthProvider";
import { getAccessToken, setAccessToken } from "@/lib/token-storage";
import { api, buildAssignment, PASSWORD, server, student, TOKEN } from "@/test/server";
import App from "./App";

function renderApp(path: string) {
  render(
    <MemoryRouter initialEntries={[path]}>
      <AuthProvider>
        <App />
      </AuthProvider>
    </MemoryRouter>,
  );
  return userEvent.setup();
}

function renderAuthenticated(path: string) {
  setAccessToken(TOKEN);
  return renderApp(path);
}

type User = ReturnType<typeof userEvent.setup>;

async function submitRegister(user: User) {
  await user.type(await screen.findByLabelText("Nombre"), student.first_name);
  await user.type(screen.getByLabelText("Apellido"), student.last_name);
  await user.type(screen.getByLabelText("Correo electrónico"), student.email);
  await user.type(screen.getByLabelText("Contraseña"), PASSWORD);
  await user.click(screen.getByRole("button", { name: "Crear cuenta" }));
}

describe("authentication", () => {
  it("registers, logs in and logs out", async () => {
    const user = renderApp("/register");
    await submitRegister(user);

    expect(await screen.findByText(/Tu cuenta fue creada/)).toBeInTheDocument();
    await user.type(screen.getByLabelText("Contraseña"), PASSWORD);
    await user.click(screen.getByRole("button", { name: "Iniciar sesión" }));

    expect(await screen.findByText("Todavía no tenés asignaciones")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Cerrar sesión" }));
    expect(await screen.findByText("Bienvenido de nuevo")).toBeInTheDocument();
    expect(getAccessToken()).toBeNull();
  });

  it("reports an email that is already registered", async () => {
    server.use(
      http.post("/api/auth/register", () =>
        HttpResponse.json({ detail: "Email is already registered" }, { status: 409 }),
      ),
    );
    const user = renderApp("/register");
    await submitRegister(user);

    expect(await screen.findByRole("alert")).toHaveTextContent("ya está registrado");
  });

  it("requires valid data to register", async () => {
    const user = renderApp("/register");
    await user.click(await screen.findByRole("button", { name: "Crear cuenta" }));

    expect(await screen.findAllByRole("alert")).toHaveLength(4);
  });

  it.each([
    [422, "Algún dato no es válido"],
    [500, "No se pudo crear la cuenta"],
  ])("reports a %i error when registering", async (status, message) => {
    server.use(http.post("/api/auth/register", () => new HttpResponse(null, { status })));
    const user = renderApp("/register");
    await submitRegister(user);

    expect(await screen.findByRole("alert")).toHaveTextContent(message);
  });

  it("redirects an authenticated student from register to the dashboard", async () => {
    renderAuthenticated("/register");

    expect(await screen.findByText(`Hola, ${student.first_name}`)).toBeInTheDocument();
  });

  it("rejects invalid credentials", async () => {
    const user = renderApp("/login");
    await user.type(await screen.findByLabelText("Correo electrónico"), student.email);
    await user.type(screen.getByLabelText("Contraseña"), "wrong");
    await user.click(screen.getByRole("button", { name: "Iniciar sesión" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("Verificá tus credenciales");
  });

  it("returns to login when the token expires", async () => {
    server.use(
      http.get("/api/assignments/", () =>
        HttpResponse.json({ detail: "Could not validate authentication" }, { status: 401 }),
      ),
    );
    renderAuthenticated("/dashboard");

    expect(await screen.findByText("Bienvenido de nuevo")).toBeInTheDocument();
    expect(getAccessToken()).toBeNull();
  });
});

describe("assignments", () => {
  it("enrolls in a session of the selected day", async () => {
    const user = renderAuthenticated("/assignments");
    await user.click(await screen.findByRole("button", { name: /Miércoles/ }));
    await user.click(screen.getByRole("button", { name: /Quimica/ }));

    const dialog = await screen.findByRole("dialog");
    expect(dialog).toHaveTextContent("Miércoles 6 de enero");
    expect(dialog).toHaveTextContent("09:00 a 11:00");
    await user.click(within(dialog).getByRole("button", { name: "Asignar" }));

    expect(await screen.findByText("Te inscribiste en Quimica.")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /Miércoles/ })).not.toBeInTheDocument();

    await user.click(screen.getByRole("link", { name: "Dashboard" }));
    expect(await screen.findByRole("cell", { name: "Quimica" })).toBeInTheDocument();
  });

  it("shows why an enrollment was rejected", async () => {
    server.use(
      http.post("/api/assignments/", () =>
        HttpResponse.json({ detail: "The session has no available capacity" }, { status: 409 }),
      ),
    );
    const user = renderAuthenticated("/assignments");
    await user.click(await screen.findByRole("button", { name: /Fisica/ }));
    await user.click(await screen.findByRole("button", { name: "Asignar" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("No es posible inscribirte");
  });

  it("changes an enrollment to another session", async () => {
    api.assignments = [buildAssignment("Fisica")];
    const user = renderAuthenticated("/dashboard");
    await user.click(await screen.findByRole("button", { name: "Cambiar" }));
    await user.click(screen.getByRole("combobox", { name: "Nueva sesión:" }));
    await user.click(await screen.findByRole("option", { name: /Quimica/ }));
    await user.click(screen.getByRole("button", { name: "Guardar cambio" }));

    expect(await screen.findByText("La asignación fue modificada.")).toBeInTheDocument();
    expect(screen.getByRole("cell", { name: "Quimica" })).toBeInTheDocument();
    expect(screen.queryByRole("cell", { name: "Fisica" })).not.toBeInTheDocument();
  });

  it("explains when there is no session to change to", async () => {
    api.sessions = api.sessions.slice(0, 1);
    api.assignments = [buildAssignment("Fisica")];
    const user = renderAuthenticated("/dashboard");
    await user.click(await screen.findByRole("button", { name: "Cambiar" }));

    expect(await screen.findByRole("dialog")).toHaveTextContent("No hay otras sesiones");
  });

  it("lists enrollments by date, with unavailable sessions last", async () => {
    api.assignments = ["Finished", "Quimica", "Removed", "Fisica"].map(buildAssignment);
    renderAuthenticated("/dashboard");
    await screen.findByRole("table");

    const [, ...rows] = screen.getAllByRole("row");
    expect(rows.map((row) => within(row).getAllByRole("cell")[0].textContent)).toEqual([
      "Fisica",
      "Quimica",
      "Sesión finalizada o no disponible",
      "Sesión finalizada o no disponible",
    ]);
  });

  it("deletes the enrollment of a session that is no longer available", async () => {
    api.assignments = [buildAssignment("Finished")];
    const user = renderAuthenticated("/dashboard");

    expect(await screen.findByText("Sesión finalizada o no disponible")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Cambiar" })).not.toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Eliminar" }));
    const dialog = await screen.findByRole("alertdialog");
    await user.click(within(dialog).getByRole("button", { name: "Eliminar" }));

    await waitFor(() => expect(api.assignments).toHaveLength(0));
    expect(await screen.findByText("Todavía no tenés asignaciones")).toBeInTheDocument();
  });

  it.each([
    ["/assignments", "button", /Fisica/],
    ["/dashboard", "heading", "Todavía no tenés asignaciones"],
  ])("allows retrying when %s cannot be loaded", async (path, role, name) => {
    // 403 is not retried automatically, so the error shows immediately.
    server.use(
      http.get("/api/sessions/", () => new HttpResponse(null, { status: 403 }), { once: true }),
    );
    const user = renderAuthenticated(path);
    await user.click(await screen.findByRole("button", { name: "Reintentar" }));

    expect(await screen.findByRole(role, { name })).toBeInTheDocument();
  });
});
