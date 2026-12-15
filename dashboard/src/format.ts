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
  const labels: Record<ClaimStatus, string> = {
    waiting: "Waiting",
    in_progress: "In progress",
    waiting_for_sign_off: "Waiting for sign-off",
    decided: "Decided",
  };
  return labels[status];
}

export function decisionLabel(decision: Decision): string {
  const labels: Record<Decision, string> = {
    approve: "Approved",
    decline: "Declined",
    refer: "Referred",
  };
  return labels[decision];
}
