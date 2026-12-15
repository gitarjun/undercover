import type { ClaimStatus, Decision } from "./api";

export function money(amount: number): string {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
  }).format(amount);
}

export function label(value: string): string {
  return value
    .split("_")
    .map((part) => `${part.charAt(0).toUpperCase()}${part.slice(1)}`)
    .join(" ");
}

export function statusLabel(status: ClaimStatus): string {
  return label(status);
}

export function decisionLabel(decision: Decision): string {
  return decision === "approve" ? "Approved" : label(decision);
}
