import { useState, type ReactNode, type SyntheticEvent } from "react";
import type { ClaimDetail, Handler } from "../api";
import { money } from "../format";
import { StatusBadge } from "./StatusBadge";

interface DecisionPanelProps {
  claim: ClaimDetail;
  handlers: Handler[];
  signOffError: string | null;
  signingOff: boolean;
  onSignOff: (handlerId: string) => Promise<void>;
}

export function DecisionPanel({
  claim,
  handlers,
  signOffError,
  signingOff,
  onSignOff,
}: Readonly<DecisionPanelProps>) {
  const authorizedHandlers = handlers.filter(
    (handler) => handler.can_approve_over_limit,
  );
  const [handlerId, setHandlerId] = useState(
    authorizedHandlers[0]?.handler_id ?? "",
  );

  const submit = (event: SyntheticEvent<HTMLFormElement>) => {
    event.preventDefault();
    void onSignOff(handlerId);
  };

  let paymentContent: ReactNode;
  if (claim.payment) {
    paymentContent = (
      <div className="payment-card">
        <span>Paid</span>
        <strong className="mono">{money(claim.payment.amount)}</strong>
        {claim.payment.signed_off_by && (
          <small>{`Signed off by ${claim.payment.signed_off_by}`}</small>
        )}
      </div>
    );
  } else if (claim.status === "waiting_for_sign_off") {
    paymentContent = (
      <form className="sign-off-form" onSubmit={submit}>
        <div>
          <label htmlFor="handler">Claims handler</label>
          <select
            id="handler"
            onChange={(event) => {
              setHandlerId(event.target.value);
            }}
            value={handlerId}
          >
            {authorizedHandlers.map((handler) => (
              <option key={handler.handler_id} value={handler.handler_id}>
                {handler.name}
              </option>
            ))}
          </select>
        </div>
        <button disabled={signingOff} type="submit">
          {signingOff ? "Signing off…" : "Sign off and release payment"}
        </button>
        {signOffError && <p className="form-error">{signOffError}</p>}
      </form>
    );
  } else {
    paymentContent = <p className="payment-note">No payment made.</p>;
  }

  return (
    <section className="panel decision-panel">
      <div className="panel-heading">
        <h2>Decision</h2>
        {claim.decision && <StatusBadge decision={claim.decision} />}
      </div>
      {!claim.decision ? (
        <p>
          {claim.status === "in_progress"
            ? "The agent is working on this claim."
            : "No decision recorded."}
        </p>
      ) : (
        <>
          <dl className="decision-facts">
            <div>
              <dt>Policy section</dt>
              <dd>{claim.section}</dd>
            </div>
            <div>
              <dt>Payout</dt>
              <dd className="mono">{money(claim.payout ?? 0)}</dd>
            </div>
          </dl>
          <p>{claim.reason}</p>
          {paymentContent}
        </>
      )}
    </section>
  );
}
