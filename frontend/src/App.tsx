import { Navigate, Route, Routes } from "react-router-dom";
import Layout from "./components/Layout";
import History from "./pages/History";
import Research from "./pages/Research";
import Result from "./pages/Result";
import ScanPage from "./pages/Scan";
import Stats from "./pages/Stats";

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<ScanPage />} />
        <Route path="scans/:id" element={<Result />} />
        <Route path="history" element={<History />} />
        <Route path="stats" element={<Stats />} />
        <Route path="research" element={<Research />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  );
}
