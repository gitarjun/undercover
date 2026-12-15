import type { ClaimStatus, Decision } from "../api";
import { decisionLabel, statusLabel } from "../format";

interface StatusBadgeProps {
  status?: ClaimStatus;
  decision?: Decision;
}

export function StatusBadge({ status, decision }: Readonly<StatusBadgeProps>) {
  if (status) {
    return (
      <span className="badge" data-value={status}>
        {statusLabel(status)}
      </span>
    );
  }
  if (!decision) return null;
  return (
    <span className="badge" data-value={decision}>
      {decisionLabel(decision)}
    </span>
  );
}
