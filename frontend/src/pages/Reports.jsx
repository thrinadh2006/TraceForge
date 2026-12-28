import { useCallback, useEffect, useState } from "react";
import AdminLayout from "../components/AdminLayout";
import { downloadHealthReportCsv, getHealthReport } from "../services/api";

const PERIODS = [7, 30, 90, 365];
const percent = (value) => value === null || value === undefined ? "—" : `${Number(value).toFixed(2)}%`;
const duration = (value) => value === null || value === undefined ? "—" : `${Number(value).toFixed(2)} min`;

function Reports() {
  const [period, setPeriod] = useState(30);
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(true);
  const [downloading, setDownloading] = useState(false);
  const [error, setError] = useState("");

  const loadReport = useCallback(async () => {
    setLoading(true);
    setError("");
    try { setReport(await getHealthReport(period)); }
    catch (requestError) { setError(requestError.message); }
    finally { setLoading(false); }
  }, [period]);

  useEffect(() => { loadReport(); }, [loadReport]);

  async function exportCsv() {
    setDownloading(true);
    setError("");
    try {
      const blob = await downloadHealthReportCsv(period);
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = `traceforge-health-${period}d.csv`;
      link.click();
      URL.revokeObjectURL(url);
    } catch (requestError) { setError(requestError.message); }
    finally { setDownloading(false); }
  }

  return (
    <AdminLayout title="API Health Reports">
      <div className="admin-intro report-controls"><div><h2>Health report</h2><p>Generated from authorized monitoring and incident records. Downtime is an interval-based estimate.</p></div><div className="admin-actions"><label htmlFor="report-period">Period</label><select id="report-period" value={period} onChange={(event) => setPeriod(Number(event.target.value))}>{PERIODS.map((days) => <option value={days} key={days}>{days} days</option>)}</select><button className="admin-primary-button" onClick={exportCsv} disabled={loading || downloading}>{downloading ? "Preparing…" : "Download CSV"}</button><button onClick={() => window.print()} disabled={!report}>Print / Save PDF</button></div></div>
      {error && <div className="admin-error" role="alert">{error}</div>}
      {loading ? <div className="admin-empty">Generating report…</div> : report ? <div className="print-report">
        <section className="admin-report-summary"><h2>TraceForge API Health Report</h2><p>Period: {new Date(report.period_start).toLocaleString()} — {new Date(report.period_end).toLocaleString()}</p><div className="admin-report-kpis"><div><span>Monitors</span><strong>{report.total_monitors}</strong></div><div><span>Incidents</span><strong>{report.total_incidents}</strong></div><div><span>Generated</span><strong>{new Date(report.generated_at).toLocaleString()}</strong></div></div></section>
        {report.monitors?.length ? <div className="admin-table-wrap"><table className="admin-table report-table"><thead><tr><th>Monitor / Endpoint</th><th>Health</th><th>Uptime</th><th>Checks</th><th>Failures</th><th>Estimated downtime</th><th>Avg response</th><th>Incidents</th><th>Resolved</th><th>Avg recovery</th></tr></thead><tbody>{report.monitors.map((item) => <tr key={item.monitor_id}><td><strong>{item.monitor_name}</strong><small>{item.endpoint}</small></td><td><span className={`admin-role-badge ${item.health_status}`}>{item.health_status.replaceAll("_", " ")}</span></td><td>{percent(item.uptime_percentage)}</td><td>{item.total_checks}</td><td>{item.failed_checks}</td><td>{item.estimated_downtime_minutes} min*</td><td>{item.average_response_time_ms === null ? "—" : `${item.average_response_time_ms} ms`}</td><td>{item.incident_count}</td><td>{item.resolved_incident_count}</td><td>{duration(item.average_resolution_minutes)}</td></tr>)}</tbody></table></div> : <div className="admin-empty">No monitors or historical checks are available for this account.</div>}
        <p className="admin-report-footnote">*Estimated downtime is failed check count multiplied by the configured check interval; it is not exact outage duration. Incidents are grouped by start time within the selected period.</p>
      </div> : <div className="admin-empty">No report data available.</div>}
    </AdminLayout>
  );
}

export default Reports;
