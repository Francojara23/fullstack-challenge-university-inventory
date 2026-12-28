import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { MemoryRouter } from "react-router";
import { describe, expect, it } from "vitest";
import App from "@/App";
import { AuthProvider } from "@/features/auth/AuthProvider";
import { setAccessToken } from "@/lib/token-storage";
import { api, buildAssignment, server, TOKEN } from "@/test/server";

const user = userEvent.setup();

async function selectNewSession() {
  await user.click(screen.getByRole("combobox"));
  await user.click(await screen.findByRole("option", { name: /Quimica/ }));
}

const dialogs = [
  {
    name: "enroll",
    path: "/assignments",
    trigger: /Fisica/,
    role: "dialog",
    fill: async () => {},
    submit: "Asignar",
    saving: "Asignando...",
    request: http.post,
    url: "/api/assignments/",
  },
  {
    name: "change",
    path: "/dashboard",
    trigger: "Cambiar",
    role: "dialog",
    fill: selectNewSession,
    submit: "Guardar cambio",
    saving: "Guardando...",
    request: http.patch,
    url: "/api/assignments/:id",
  },
  {
    name: "delete",
    path: "/dashboard",
    trigger: "Eliminar",
    role: "alertdialog",
    fill: async () => {},
    submit: "Eliminar",
    saving: "Eliminando...",
    request: http.delete,
    url: "/api/assignments/:id",
  },
];

describe.each(dialogs)("$name dialog", (dialog) => {
  async function openDialog() {
    if (dialog.path === "/dashboard") {
      api.assignments = [buildAssignment("Fisica")];
    }
    setAccessToken(TOKEN);
    render(
      <MemoryRouter initialEntries={[dialog.path]}>
        <AuthProvider>
          <App />
        </AuthProvider>
      </MemoryRouter>,
    );
    await user.click(await screen.findByRole("button", { name: dialog.trigger }));
    await screen.findByRole(dialog.role);
  }

  it("closes without saving", async () => {
    await openDialog();
    const before = [...api.assignments];
    await user.keyboard("{Escape}");

    expect(screen.queryByRole(dialog.role)).not.toBeInTheDocument();
    expect(api.assignments).toEqual(before);
  });

  it("shows an error and stays open while a new attempt is being saved", async () => {
    server.use(
      dialog.request(dialog.url, () => new HttpResponse(null, { status: 500 }), { once: true }),
    );
    await openDialog();
    await dialog.fill();
    await user.click(screen.getByRole("button", { name: dialog.submit }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Intentá nuevamente");

    let finishSaving = () => {};
    const saved = new Promise<void>((resolve) => {
      finishSaving = resolve;
    });
    // Without a response, MSW continues with the default handler.
    server.use(dialog.request(dialog.url, () => saved));
    const submit = await screen.findByRole("button", { name: dialog.submit });
    await waitFor(() => expect(submit).toBeEnabled());
    await user.click(submit);
    expect(await screen.findByRole("button", { name: dialog.saving })).toBeDisabled();
    await user.keyboard("{Escape}");
    expect(screen.getByRole(dialog.role)).toBeInTheDocument();

    finishSaving();
    await waitFor(() => expect(screen.queryByRole(dialog.role)).not.toBeInTheDocument());
  });
});
