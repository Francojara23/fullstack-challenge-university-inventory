import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router";
import { expect, it } from "vitest";
import App from "@/App";
import { AuthProvider } from "@/features/auth/AuthProvider";

it("shows the 404 page for an unknown route and links back to the start", async () => {
  render(
    <MemoryRouter initialEntries={["/unknown"]}>
      <AuthProvider>
        <App />
      </AuthProvider>
    </MemoryRouter>,
  );

  expect(screen.getByText("Página no encontrada")).toBeInTheDocument();
  await userEvent.click(screen.getByRole("link", { name: "Volver al inicio" }));

  expect(await screen.findByText("Bienvenido de nuevo")).toBeInTheDocument();
});
