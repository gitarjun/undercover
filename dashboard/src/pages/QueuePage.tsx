import { useCallback } from "react";
import { Link } from "react-router";
import { getClaims, type ClaimStatus } from "../api";
import { StatusBadge } from "../components/StatusBadge";
import { label, money } from "../format";
import { usePolling } from "../usePolling";

const statuses: ClaimStatus[] = [
  "waiting",
  "in_progress",
  "waiting_for_sign_off",
  "decided",
];

export function QueuePage() {
  const load = useCallback(() => getClaims(), []);
  const { data: claims, error } = usePolling(load);

  if (error)
    return <p className="notice error">Could not load the claims queue.</p>;
  if (!claims) return <p className="notice">Loading claims…</p>;

  return (
    <>
      <section className="page-heading">
        <p className="eyebrow">Claims operations</p>
        <h1>Claims queue</h1>
        <p className="tagline">Every claim, clearly accounted for.</p>
      </section>

      <section className="status-grid" aria-label="Queue status counts">
        {statuses.map((status) => (
          <article className="status-card" data-status={status} key={status}>
            <span>{label(status)}</span>
            <strong>
              {claims.filter((claim) => claim.status === status).length}
            </strong>
          </article>
        ))}
      </section>

      <section className="panel queue-panel">
        <div className="panel-heading">
          <h2>All claims</h2>
          <span>{claims.length} total</span>
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Claim</th>
                <th>Customer</th>
                <th>Type</th>
                <th>Summary</th>
                <th>Amount</th>
                <th>Submitted</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {claims.map((claim) => (
                <tr key={claim.claim_id}>
                  <td>
                    <Link
                      className="mono link"
                      to={`/claims/${claim.claim_id}`}
                    >
                      {claim.claim_id}
                    </Link>
                  </td>
                  <td>{claim.customer_name}</td>
                  <td>{label(claim.claim_type)}</td>
                  <td>{claim.summary}</td>
                  <td className="mono">{money(claim.amount_claimed)}</td>
                  <td>{claim.submitted_on}</td>
                  <td>
                    <div className="queue-outcome">
                      <StatusBadge status={claim.status} />
                      {claim.decision && (
                        <StatusBadge decision={claim.decision} />
                      )}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </>
  );
}
