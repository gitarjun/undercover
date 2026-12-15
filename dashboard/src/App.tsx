import { Link, Route, Routes } from "react-router";
import { ClaimPage } from "./pages/ClaimPage";
import { InstructionsPage } from "./pages/InstructionsPage";
import { QueuePage } from "./pages/QueuePage";
import "./styles.css";

export function App() {
  return (
    <div className="app-shell">
      <header className="site-header">
        <Link className="brand" to="/">
          <span className="brand-mark">U</span>
          <span>UnderCover</span>
        </Link>
        <nav aria-label="Main navigation">
          <Link to="/">Claims</Link>
          <Link to="/instructions">Instructions</Link>
        </nav>
      </header>
      <main className="page-content">
        <Routes>
          <Route path="/" element={<QueuePage />} />
          <Route path="/claims/:claimId" element={<ClaimPage />} />
          <Route path="/instructions" element={<InstructionsPage />} />
        </Routes>
      </main>
    </div>
  );
}
