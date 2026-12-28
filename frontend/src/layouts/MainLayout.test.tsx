import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router";
import { expect, it } from "vitest";
import { AuthProvider } from "@/features/auth/AuthProvider";
import { MainLayout } from "./MainLayout";

it.each([
  ["the Escape key", () => userEvent.keyboard("{Escape}")],
  ["the close button", () => userEvent.click(screen.getByRole("button", { name: "Cerrar menú" }))],
  ["the backdrop", () => userEvent.click(document.querySelector(".mobile-backdrop")!)],
])("opens the mobile menu and closes it with %s", async (_, close) => {
  render(
    <MemoryRouter>
      <AuthProvider>
        <MainLayout />
      </AuthProvider>
    </MemoryRouter>,
  );
  const sidebar = screen.getByRole("complementary", { name: "Navegación principal" });

  await userEvent.click(screen.getByRole("button", { name: "Abrir menú" }));
  expect(sidebar).toHaveClass("open");

  await close();
  expect(sidebar).not.toHaveClass("open");
});
