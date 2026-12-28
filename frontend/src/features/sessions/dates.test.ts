import { expect, it } from "vitest";
import { buildSession } from "@/test/server";
import { groupByDay } from "./dates";

it("keeps a session that ends after midnight on the day it starts", () => {
  const session = buildSession("Night", "2027-01-05T22:00", "2027-01-06T01:00");

  expect([...groupByDay([session])]).toEqual([["2027-01-05", [session]]]);
});
