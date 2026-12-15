import { useCallback, useState } from "react";
import { Link, useParams } from "react-router";
import {
  getClaim,
  getClaimHistory,
  getHandlers,
  getPolicy,
  getSteps,
  signOffClaim,
  type AgentStep,
  type ClaimDetail,
  type Handler,
  type Policy,
  type PreviousClaim,
} from "../api";
import { AgentProgress } from "../components/AgentProgress";
import { DecisionPanel } from "../components/DecisionPanel";
import { StatusBadge } from "../components/StatusBadge";
import { label, money } from "../format";
import { usePolling } from "../usePolling";

interface ClaimPageData {
  claim: ClaimDetail | null;
  policy: Policy | null;
  history: PreviousClaim[];
  steps: AgentStep[];
  handlers: Handler[];
}

async function loadClaimPage(claimId: string): Promise<ClaimPageData> {
  const claim = await getClaim(claimId);
  if (!claim) {
    return { claim: null, policy: null, history: [], steps: [], handlers: [] };
  }
  const [policy, history, steps, handlers] = await Promise.all([
    getPolicy(claim.policy_id),
    getClaimHistory(claim.customer_id),
    getSteps(claim.claim_id),
    getHandlers(),
  ]);
  return { claim, policy, history, steps, handlers };
}

export function ClaimPage() {
  const { claimId = "" } = useParams();
  const load = useCallback(() => loadClaimPage(claimId), [claimId]);
  const { data, error, refresh } = usePolling(load);
  const [signOffError, setSignOffError] = useState<string | null>(null);
  const [signingOff, setSigningOff] = useState(false);

  const handleSignOff = async (handlerId: string) => {
    setSigningOff(true);
    setSignOffError(null);
    try {
      await signOffClaim(claimId, handlerId);
      await refresh();
    } catch (signOffFailure) {
      setSignOffError(
        signOffFailure instanceof Error
          ? signOffFailure.message
          : "Could not sign off this claim.",
      );
    } finally {
      setSigningOff(false);
    }
  };

  if (error) return <p className="notice error">Could not load this claim.</p>;
  if (!data) return <p className="notice">Loading claim…</p>;
  if (!data.claim || !data.policy) {
    return (
      <section className="empty-state panel">
        <h1>Claim not found</h1>
        <Link className="link" to="/">
          Return to the queue
        </Link>
      </section>
    );
  }

  const { claim, policy, history, steps, handlers } = data;
  return (
    <>
      <Link className="back-link" to="/">
        ← Claims queue
      </Link>
      <section className="claim-heading panel">
        <div>
          <p className="eyebrow mono">{claim.claim_id}</p>
          <h1>{claim.customer_name}</h1>
          <p>{claim.summary}</p>
        </div>
        <StatusBadge status={claim.status} />
      </section>

      <div className="claim-workflow">
        <AgentProgress steps={steps} />
        <DecisionPanel
          claim={claim}
          handlers={handlers}
          onSignOff={handleSignOff}
          signOffError={signOffError}
          signingOff={signingOff}
        />
      </div>

      <div className="two-column">
        <section className="panel">
          <h2>What happened</h2>
          <p>{claim.story}</p>
          <dl className="facts">
            <div>
              <dt>Claim type</dt>
              <dd>{label(claim.claim_type)}</dd>
            </div>
            <div>
              <dt>Incident date</dt>
              <dd>{claim.incident_date}</dd>
            </div>
            <div>
              <dt>Location</dt>
              <dd>{claim.incident_location}</dd>
            </div>
            <div>
              <dt>Amount claimed</dt>
              <dd className="mono">{money(claim.amount_claimed)}</dd>
            </div>
          </dl>
        </section>

        <section className="panel">
          <h2>Policy</h2>
          <dl className="facts">
            <div>
              <dt>Policy</dt>
              <dd className="mono">{policy.policy_id}</dd>
            </div>
            <div>
              <dt>Plan</dt>
              <dd>{label(policy.plan)}</dd>
            </div>
            <div>
              <dt>Add-ons</dt>
              <dd>
                {policy.add_ons.length
                  ? policy.add_ons.map(label).join(", ")
                  : "None"}
              </dd>
            </div>
            <div>
              <dt>Purchased</dt>
              <dd>{policy.purchased_on}</dd>
            </div>
            <div>
              <dt>Trip</dt>
              <dd>{policy.trip.destination}</dd>
            </div>
            <div>
              <dt>Dates</dt>
              <dd>{`${policy.trip.departs_on} to ${policy.trip.returns_on}`}</dd>
            </div>
            <div>
              <dt>Trip cost</dt>
              <dd className="mono">{money(policy.trip.trip_cost)}</dd>
            </div>
            <div>
              <dt>Travelers</dt>
              <dd>{policy.travelers.join(", ")}</dd>
            </div>
          </dl>
        </section>
      </div>

      <section className="panel">
        <div className="panel-heading">
          <h2>Claimed items</h2>
          <strong className="mono">{money(claim.amount_claimed)}</strong>
        </div>
        <div className="card-grid">
          {claim.items.map((item) => (
            <article className="subtle-card" key={item.description}>
              <span>{label(item.category)}</span>
              <h3>{item.description}</h3>
              <strong className="mono">{money(item.amount)}</strong>
            </article>
          ))}
        </div>
      </section>

      <section className="panel">
        <h2>Documents</h2>
        <div className="stack">
          {claim.documents.map((document) => (
            <article className="document" key={document.name}>
              <span>{label(document.type)}</span>
              <h3>{document.name}</h3>
              <p>{document.content}</p>
            </article>
          ))}
        </div>
      </section>

      <section className="panel">
        <h2>Earlier claims</h2>
        {history.length === 0 ? (
          <p>No earlier claims.</p>
        ) : (
          <div className="stack">
            {history.map((previous) => (
              <article className="previous-claim" key={previous.claim_id}>
                <span className="mono">{previous.claim_id}</span>
                <strong>{previous.summary}</strong>
                <span>{`${label(previous.outcome)} · ${money(previous.amount_paid)}`}</span>
              </article>
            ))}
          </div>
        )}
      </section>
    </>
  );
}
