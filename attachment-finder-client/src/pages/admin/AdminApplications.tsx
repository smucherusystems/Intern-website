import { useEffect, useState } from "react";
import api from "../../services/api";
import { FileText } from "lucide-react";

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

export default function AdminApplications() {
  const [applications, setApplications] = useState<AdminApplication[]>([]);
  const [loading, setLoading] = useState(true);
  const [filterStatus, setFilterStatus] = useState("");
  const [message, setMessage] = useState({ type: "", text: "" });

  const fetchApplications = async () => {
    try {
      const params = filterStatus ? `?status=${filterStatus}` : "";
      const res = await api.get(`/api/admin/applications${params}`);
      setApplications(res.data);
    } catch {
      // ignore
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchApplications();
  }, [filterStatus]);

  const updateStatus = async (appId: number, newStatus: string) => {
    try {
      await api.put(`/api/admin/applications/${appId}/status`, { status: newStatus });
      setMessage({ type: "success", text: `Status updated to ${newStatus}` });
      fetchApplications();
    } catch {
      setMessage({ type: "error", text: "Failed to update status" });
    }
  };

  const statusColor = (status: string) => {
    const colors: Record<string, string> = {
      sent: "bg-blue-100 text-blue-800",
      viewed: "bg-yellow-100 text-yellow-800",
      responded: "bg-purple-100 text-purple-800",
      shortlisted: "bg-orange-100 text-orange-800",
      accepted: "bg-green-100 text-green-800",
    };
    return colors[status] || "bg-gray-100 text-gray-800";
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
        <h1 className="text-2xl font-bold text-gray-900">Applications</h1>
        <select
          value={filterStatus}
          onChange={(e) => setFilterStatus(e.target.value)}
          className="px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-green-500 outline-none"
        >
          <option value="">All Statuses</option>
          {STATUSES.map((s) => (
            <option key={s} value={s}>
              {s.charAt(0).toUpperCase() + s.slice(1)}
            </option>
          ))}
        </select>
      </div>

      {message.text && (
        <div
          className={`px-4 py-3 rounded-lg text-sm ${
            message.type === "success" ? "bg-green-50 text-green-700" : "bg-red-50 text-red-700"
          }`}
        >
          {message.text}
        </div>
      )}

      <div className="bg-white rounded-xl shadow-sm border overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="bg-gray-50">
              <tr>
                <th className="text-left px-4 py-3 font-medium text-gray-600">Student</th>
                <th className="text-left px-4 py-3 font-medium text-gray-600">Company</th>
                <th className="text-left px-4 py-3 font-medium text-gray-600">Course</th>
                <th className="text-left px-4 py-3 font-medium text-gray-600">Status</th>
                <th className="text-left px-4 py-3 font-medium text-gray-600">Date</th>
                <th className="text-right px-4 py-3 font-medium text-gray-600">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y">
              {applications.map((app) => (
                <tr key={app.id} className="hover:bg-gray-50">
                  <td className="px-4 py-3">
                    <p className="font-medium">{app.student_name || "—"}</p>
                    <p className="text-xs text-gray-500">{app.student_email}</p>
                  </td>
                  <td className="px-4 py-3">
                    <p className="font-medium">{app.company_name}</p>
                    <p className="text-xs text-gray-500">{app.company_category}</p>
                  </td>
                  <td className="px-4 py-3 text-gray-600">
                    <p>{app.student_course || "—"}</p>
                    <p className="text-xs text-gray-500">{app.student_institution || ""}</p>
                  </td>
                  <td className="px-4 py-3">
                    <span className={`px-2.5 py-1 rounded-full text-xs font-medium capitalize ${statusColor(app.status)}`}>
                      {app.status}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-gray-500 text-xs">
                    {new Date(app.applied_at).toLocaleDateString()}
                  </td>
                  <td className="px-4 py-3">
                    <select
                      value={app.status}
                      onChange={(e) => updateStatus(app.id, e.target.value)}
                      className="text-xs px-2 py-1 border border-gray-300 rounded focus:ring-2 focus:ring-green-500 outline-none"
                    >
                      {STATUSES.map((s) => (
                        <option key={s} value={s}>
                          {s.charAt(0).toUpperCase() + s.slice(1)}
                        </option>
                      ))}
                    </select>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {applications.length === 0 && (
          <div className="p-8 text-center text-gray-500">
            <FileText className="h-12 w-12 mx-auto mb-2 text-gray-300" />
            <p>No applications found</p>
          </div>
        )}
      </div>
    </div>
  );
}
