import { useEffect, useState } from "react";
import { getInstructions } from "../api";

export function InstructionsPage() {
  const [instructions, setInstructions] = useState<string | null>(null);
  const [error, setError] = useState(false);

  useEffect(() => {
    void getInstructions()
      .then((value) => {
        setInstructions(value);
      })
      .catch(() => {
        setError(true);
      });
  }, []);

  if (error)
    return <p className="notice error">Could not load instructions.</p>;
  if (!instructions) return <p className="notice">Loading instructions…</p>;

  return (
    <>
      <section className="page-heading">
        <p className="eyebrow">Agent configuration</p>
        <h1>Instructions</h1>
        <p className="tagline">The rules the UnderCover Agent reads.</p>
      </section>
      <section className="panel instructions-panel">
        <pre>{instructions}</pre>
      </section>
    </>
  );
}
