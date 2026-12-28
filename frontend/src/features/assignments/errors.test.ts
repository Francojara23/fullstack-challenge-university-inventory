import { expect, it } from "vitest";
import { HttpError } from "@/lib/http-client";
import { getEnrollmentErrorMessage } from "./errors";

it.each([
  ["a session that is gone", new HttpError(404, "Session not found"), "ya no está disponible"],
  ["a rejected enrollment", new HttpError(409, "Session full"), "No es posible inscribirte"],
  ["an unexpected HTTP error", new HttpError(500, "Server error"), "Intentá nuevamente"],
  ["a network failure", new Error("Network Error"), "Intentá nuevamente"],
])("explains %s", (_, error, message) => {
  expect(getEnrollmentErrorMessage(error)).toContain(message);
});
