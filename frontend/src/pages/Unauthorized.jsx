export default function Unauthorized() {
  return <main className="unauthorized-page"><div className="unauthorized-icon">!</div><p className="eyebrow">403 · ACCESS RESTRICTED</p><h1>You don’t have access to this area</h1><p>This page is reserved for another TaskFlow role. Your account and session are still active.</p><a href="#/employee/dashboard">Return to my dashboard</a></main>;
}
