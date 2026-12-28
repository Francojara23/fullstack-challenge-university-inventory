import { describe, expect, it } from "vitest";
import { buildAssignment, buildSession } from "@/test/server";
import { getEnrollableSessions } from "./availability";

const enrolled = buildSession("Enrolled", "2027-01-05T08:00", "2027-01-05T10:00");
const overlapping = buildSession("Overlapping", "2027-01-05T09:00", "2027-01-05T11:00");
const consecutive = buildSession("Consecutive", "2027-01-05T10:00", "2027-01-05T12:00");
const full = buildSession("Full", "2027-01-06T08:00", "2027-01-06T10:00", 0);
const sessions = [enrolled, overlapping, consecutive, full];
const assignment = buildAssignment(enrolled.id);

describe("getEnrollableSessions", () => {
  it("excludes full, already enrolled and overlapping sessions", () => {
    expect(getEnrollableSessions(sessions, [assignment])).toEqual([consecutive]);
  });

  it("ignores the schedule of the enrollment being changed", () => {
    expect(getEnrollableSessions(sessions, [assignment], assignment.id)).toEqual([
      overlapping,
      consecutive,
    ]);
  });
});
