import { expect, it } from "vitest";
import { decisionLabel, label, money, statusLabel } from "./format";

it("formats money in US dollars", () => {
  expect(money(1150)).toBe("$1,150.00");
});

it("formats labels for people", () => {
  expect(label("trip_delay")).toBe("Trip Delay");
  expect(statusLabel("waiting_for_sign_off")).toBe("Waiting For Sign Off");
  expect(decisionLabel("approve")).toBe("Approved");
});
