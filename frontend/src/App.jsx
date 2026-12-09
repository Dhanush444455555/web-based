import { Link, NavLink, Route, Routes } from "react-router-dom";
import HomePage from "./pages/HomePage";
import ResultsPage from "./pages/ResultsPage";
import PageDetailPage from "./pages/PageDetailPage";
import AdminPage from "./pages/AdminPage";

export default function App() {
  return (
    <>
      <header className="topbar">
        <Link to="/" className="brand" style={{ textDecoration: "none", color: "inherit" }}>
          <span className="brand-badge">IIR</span>
          <span>Web Page Ranking</span>
        </Link>
        <nav className="nav-links">
          <NavLink to="/" end className={({ isActive }) => (isActive ? "active" : "")}>
            Search
          </NavLink>
          <NavLink to="/admin" className={({ isActive }) => (isActive ? "active" : "")}>
            Crawler &amp; Ranking Admin
          </NavLink>
        </nav>
      </header>

      <Routes>
        <Route path="/" element={<HomePage />} />
        <Route path="/index.html" element={<HomePage />} />
        <Route path="/results" element={<ResultsPage />} />
        <Route path="/results.html" element={<ResultsPage />} />
        <Route path="/page" element={<PageDetailPage />} />
        <Route path="/page.html" element={<PageDetailPage />} />
        <Route path="/admin" element={<AdminPage />} />
        <Route path="/admin.html" element={<AdminPage />} />
      </Routes>
    </>
  );
}
