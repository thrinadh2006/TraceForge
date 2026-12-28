import { useCallback, useEffect, useState } from "react";

import AdminLayout from "../components/AdminLayout";
import { getNotifications } from "../services/api";

import "./Notifications.css";

function Notifications() {
  const [notifications, setNotifications] = useState([]);
  const [status, setStatus] = useState("all");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadNotifications = useCallback(async () => {
    setLoading(true);
    setError("");

    try {
      const data = await getNotifications(
        status === "all" ? null : status,
        100
      );

      setNotifications(Array.isArray(data) ? data : []);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [status]);

  useEffect(() => {
    loadNotifications();
  }, [loadNotifications]);

  return (
    <AdminLayout title="Notification History">
      <section className="notifications-page">
        <div className="notifications-toolbar">
          <div>
            <h2>Email Delivery</h2>

            <p>
              Review notification delivery status and retry attempts.
            </p>
          </div>

          <select
            value={status}
            onChange={(event) => setStatus(event.target.value)}
            aria-label="Filter notification deliveries by status"
          >
            <option value="all">All statuses</option>
            <option value="pending">Pending</option>
            <option value="processing">Processing</option>
            <option value="sent">Sent</option>
            <option value="failed">Failed</option>
          </select>
        </div>

        {loading && (
          <div className="notifications-loading">
            Loading notifications...
          </div>
        )}

        {error && (
          <div className="notifications-error" role="alert">
            <strong>Unable to load notifications</strong>

            <p>{error}</p>

            <button onClick={loadNotifications} type="button">
              Try Again
            </button>
          </div>
        )}

        {!loading && !error && notifications.length === 0 && (
          <div className="notifications-empty">
            No notification deliveries found.
          </div>
        )}

        {!loading && !error && notifications.length > 0 && (
          <div className="notifications-table-wrap">
            <table className="notifications-table">
              <thead>
                <tr>
                  <th>Type</th>
                  <th>Subject</th>
                  <th>Status</th>
                  <th>Attempts</th>
                  <th>Created</th>
                </tr>
              </thead>

              <tbody>
                {notifications.map((item) => (
                  <tr key={item.id}>
                    <td>{item.notification_type}</td>

                    <td>{item.subject}</td>

                    <td>
                      <span
                        className={`notification-status ${item.status}`}
                      >
                        {item.status}
                      </span>
                    </td>

                    <td>
                      {item.attempts}/{item.max_attempts}
                    </td>

                    <td>
                      {item.created_at
                        ? new Date(item.created_at).toLocaleString()
                        : "--"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </AdminLayout>
  );
}

export default Notifications;