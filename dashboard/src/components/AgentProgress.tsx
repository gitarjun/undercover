import type { AgentStep } from "../api";

interface ToolCallContent {
  name: string;
  args: Record<string, unknown>;
}

interface ToolResultContent {
  name: string;
  content: string;
}

interface AgentProgressProps {
  steps: AgentStep[];
}

export function AgentProgress({ steps }: Readonly<AgentProgressProps>) {
  return (
    <section className="panel progress-panel">
      <div className="panel-heading">
        <h2>Agent progress</h2>
        <span>{steps.length} steps</span>
      </div>
      {steps.length === 0 ? (
        <p>No agent steps yet.</p>
      ) : (
        <ol className="timeline">
          {steps.map((step) => {
            if (step.kind === "tool_call") {
              const call = JSON.parse(step.content) as ToolCallContent;
              return (
                <li
                  className="timeline-step"
                  data-kind={step.kind}
                  key={step.step_id}
                >
                  <span className="step-label">Tool call</span>
                  <strong className="mono">{call.name}</strong>
                  <pre>{JSON.stringify(call.args, null, 2)}</pre>
                </li>
              );
            }
            if (step.kind === "tool_result") {
              const result = JSON.parse(step.content) as ToolResultContent;
              return (
                <li
                  className="timeline-step"
                  data-kind={step.kind}
                  key={step.step_id}
                >
                  <details>
                    <summary>
                      <span className="step-label">Tool result</span>
                      <strong className="mono">{result.name}</strong>
                    </summary>
                    <pre>{result.content}</pre>
                  </details>
                </li>
              );
            }
            return (
              <li
                className="timeline-step"
                data-kind={step.kind}
                key={step.step_id}
              >
                <span className="step-label">Agent message</span>
                <p>{step.content}</p>
              </li>
            );
          })}
        </ol>
      )}
    </section>
  );
}
