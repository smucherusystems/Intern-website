import { useEffect, useState, useCallback } from "react";
import api from "../../services/api";
import { FileText, CheckCircle, AlertCircle, RefreshCw } from "lucide-react";

interface AdminApplication {
  id: number;
  student_name: string;
  student_email: string;
  student_course: string;
  student_institution: string;
  company_name: string;
  company_category: string;
  status: string;
  email_sent: boolean;
  applied_at: string;
  updated_at: string;
}

const STATUSES = ["sent", "viewed", "responded", "shortlisted", "accepted"];

const STATUS_COLORS: Record<string, string> = {
  sent: "bg-blue-100 text-blue-800",
  viewed: "bg-yellow-100 text-yellow-800",
  responded: "bg-purple-100 text-purple-800",
  shortlisted: "bg-orange-100 text-orange-800",
  accepted: "bg-green-100 text-green-800",
  paid: "bg-emerald-100 text-emerald-800",
};

export default function AdminApplications() {
  const [applications, setApplications] = useState<AdminApplication[]>([]);
  const [loading, setLoading] = useState(true);
  const [filterStatus, setFilterStatus] = useState("");
  const [updating, setUpdating] = useState<number | null>(null);
  const [message, setMessage] = useState({ type: "", text: "" });

  const fetchApplications = useCallback(async () => {
    try {
      const params = filterStatus ? `?status=${filterStatus}` : "";
      const res = await api.get(`/api/admin/applications${params}`);
      setApplications(res.data);
    } catch {
      // ignore
    } finally {
      setLoading(false);
    }
  }, [filterStatus]);

  useEffect(() => {
    fetchApplications();
  }, [fetchApplications]);

  const updateStatus = async (appId: number, newStatus: string) => {
    setUpdating(appId);
    try {
      await api.put(`/api/admin/applications/${appId}/status`, { status: newStatus });
      setMessage({ type: "success", text: `Status updated to "${newStatus}" — student notified` });
      await fetchApplications();
    } catch (err: unknown) {
      const error = err as { response?: { data?: { detail?: string } } };
      setMessage({ type: "error", text: error.response?.data?.detail || "Failed to update status" });
    } finally {
      setUpdating(null);
      setTimeout(() => setMessage({ type: "", text: "" }), 4000);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-green-700" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <h1 className="text-2xl font-bold text-gray-900">
          Applications ({applications.length})
        </h1>
        <div className="flex items-center gap-3">
          <select
            value={filterStatus}
            onChange={(e) => setFilterStatus(e.target.value)}
            className="px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-green-500 outline-none text-sm"
          >
            <option value="">All Statuses</option>
            {[...STATUSES, "paid"].map((s) => (
              <option key={s} value={s}>
                {s.charAt(0).toUpperCase() + s.slice(1)}
              </option>
            ))}
          </select>
          <button
            onClick={() => fetchApplications()}
            className="flex items-center gap-1.5 text-sm text-gray-500 hover:text-gray-700 px-3 py-2 border rounded-lg"
          >
            <RefreshCw className="h-4 w-4" />
            Refresh
          </button>
        </div>
      </div>

      {message.text && (
        <div className={`px-4 py-3 rounded-lg text-sm flex items-center gap-2 ${
          message.type === "success" ? "bg-green-50 text-green-700" : "bg-red-50 text-red-700"
        }`}>
          {message.type === "success"
            ? <CheckCircle className="h-4 w-4 flex-shrink-0" />
            : <AlertCircle className="h-4 w-4 flex-shrink-0" />}
          {message.text}
        </div>
      )}

      {applications.length === 0 ? (
        <div className="bg-white rounded-xl shadow-sm border p-8 text-center text-gray-500">
          <FileText className="h-12 w-12 mx-auto mb-2 text-gray-300" />
          <p>No applications found</p>
        </div>
      ) : (
        <div className="bg-white rounded-xl shadow-sm border overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="bg-gray-50 border-b">
                  <th className="px-4 py-3 text-left font-semibold text-gray-700">Student</th>
                  <th className="px-4 py-3 text-left font-semibold text-gray-700">Company</th>
                  <th className="px-4 py-3 text-left font-semibold text-gray-700">Date Applied</th>
                  <th className="px-4 py-3 text-left font-semibold text-gray-700">Status</th>
                  <th className="px-4 py-3 text-left font-semibold text-gray-700">Update Status</th>
                </tr>
              </thead>
              <tbody className="divide-y">
                {applications.map((app) => (
                  <tr key={app.id} className="hover:bg-gray-50">
                    <td className="px-4 py-3">
                      <p className="font-medium text-gray-900">{app.student_name}</p>
                      <p className="text-xs text-gray-500">{app.student_email}</p>
                      <p className="text-xs text-gray-400">{app.student_course} — {app.student_institution}</p>
                    </td>
                    <td className="px-4 py-3">
                      <p className="font-medium text-gray-900">{app.company_name}</p>
                      <p className="text-xs text-gray-500">{app.company_category}</p>
                    </td>
                    <td className="px-4 py-3 text-gray-600 whitespace-nowrap">
                      {new Date(app.applied_at).toLocaleDateString("en-KE")}
                    </td>
                    <td className="px-4 py-3">
                      <span className={`inline-flex px-2.5 py-1 rounded-full text-xs font-semibold ${
                        STATUS_COLORS[app.status] || "bg-gray-100 text-gray-800"
                      }`}>
                        {app.status}
                      </span>
                    </td>
                    <td className="px-4 py-3">
                      {app.status !== "paid" ? (
                        <div className="flex items-center gap-2">
                          <select
                            defaultValue={app.status}
                            onChange={(e) => updateStatus(app.id, e.target.value)}
                            disabled={updating === app.id}
                            className="px-2 py-1.5 border border-gray-300 rounded-lg text-xs focus:ring-2 focus:ring-green-500 outline-none disabled:opacity-50"
                          >
                            {STATUSES.map((s) => (
                              <option key={s} value={s}>
                                {s.charAt(0).toUpperCase() + s.slice(1)}
                              </option>
                            ))}
                          </select>
                          {updating === app.id && (
                            <RefreshCw className="h-3.5 w-3.5 animate-spin text-gray-400" />
                          )}
                        </div>
                      ) : (
                        <span className="text-xs text-gray-400 italic">Payment received</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
