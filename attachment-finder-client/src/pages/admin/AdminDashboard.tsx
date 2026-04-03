import { useEffect, useState } from "react";
import api from "../../services/api";
import { Users, Building2, FileText, CreditCard, TrendingUp, CheckSquare } from "lucide-react";
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from "recharts";

interface Stats {
  total_students: number;
  total_companies: number;
  verified_companies: number;
  total_applications: number;
  total_payments: number;
  total_revenue_kes: number;
  application_statuses: Record<string, number>;
  recent_applications: {
    applied_at: string;
    student: string;
    company: string;
    status: string;
  }[];
}

const STATUS_COLORS: Record<string, string> = {
  sent: "#3b82f6",
  viewed: "#eab308",
  responded: "#a855f7",
  shortlisted: "#f97316",
  accepted: "#22c55e",
  paid: "#10b981",
};

export default function AdminDashboard() {
  const [stats, setStats] = useState<Stats | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get("/api/admin/stats")
      .then((res) => setStats(res.data))
      .finally(() => setLoading(false));
  }, []);

  if (loading || !stats) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-green-700" />
      </div>
    );
  }

  const chartData = Object.entries(stats.application_statuses).map(([status, count]) => ({
    name: status.charAt(0).toUpperCase() + status.slice(1),
    count,
    fill: STATUS_COLORS[status] || "#6b7280",
  }));

  const statCards = [
    {
      label: "Total Students",
      value: stats.total_students,
      icon: Users,
      color: "bg-blue-100 text-blue-700",
    },
    {
      label: "Companies",
      value: `${stats.verified_companies} / ${stats.total_companies}`,
      sublabel: "verified / total",
      icon: Building2,
      color: "bg-purple-100 text-purple-700",
    },
    {
      label: "Applications",
      value: stats.total_applications,
      icon: FileText,
      color: "bg-orange-100 text-orange-700",
    },
    {
      label: "Payments",
      value: stats.total_payments,
      icon: CreditCard,
      color: "bg-green-100 text-green-700",
    },
    {
      label: "Revenue",
      value: `KES ${stats.total_revenue_kes.toLocaleString("en-KE")}`,
      icon: TrendingUp,
      color: "bg-emerald-100 text-emerald-700",
    },
    {
      label: "Accepted",
      value: stats.application_statuses["accepted"] ?? 0,
      icon: CheckSquare,
      color: "bg-green-100 text-green-700",
    },
  ];

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold text-gray-900">Admin Dashboard</h1>

      {/* Stats Grid */}
      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
        {statCards.map((card) => (
          <div key={card.label} className="bg-white rounded-xl p-4 shadow-sm border">
            <div className={`inline-flex p-2 rounded-lg ${card.color} mb-3`}>
              <card.icon className="h-5 w-5" />
            </div>
            <p className="text-2xl font-bold text-gray-900">{card.value}</p>
            <p className="text-xs text-gray-500 mt-1">{card.sublabel || card.label}</p>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Applications by Status Chart */}
        <div className="bg-white rounded-xl shadow-sm border p-6">
          <h2 className="text-lg font-semibold mb-4">Applications by Status</h2>
          {chartData.length > 0 ? (
            <ResponsiveContainer width="100%" height={220}>
              <BarChart data={chartData} margin={{ top: 4, right: 4, left: -20, bottom: 0 }}>
                <XAxis dataKey="name" tick={{ fontSize: 12 }} />
                <YAxis tick={{ fontSize: 12 }} allowDecimals={false} />
                <Tooltip
                  formatter={(value: number) => [value, "Applications"]}
                  contentStyle={{ borderRadius: "8px", border: "1px solid #e5e7eb" }}
                />
                <Bar dataKey="count" radius={[4, 4, 0, 0]}>
                  {chartData.map((entry, index) => (
                    <Cell key={index} fill={entry.fill} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <p className="text-gray-400 text-sm text-center py-12">No application data yet</p>
          )}
        </div>

        {/* Recent Applications */}
        <div className="bg-white rounded-xl shadow-sm border">
          <div className="px-6 py-4 border-b">
            <h2 className="text-lg font-semibold">Recent Applications</h2>
          </div>
          {stats.recent_applications.length === 0 ? (
            <p className="text-gray-400 text-sm text-center py-12">No applications yet</p>
          ) : (
            <div className="divide-y">
              {stats.recent_applications.map((item, i) => (
                <div key={i} className="px-4 py-3 flex items-start justify-between gap-3">
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-medium text-gray-900 truncate">{item.student}</p>
                    <p className="text-xs text-gray-500 truncate">→ {item.company}</p>
                  </div>
                  <div className="flex flex-col items-end flex-shrink-0">
                    <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${
                      STATUS_COLORS[item.status] ? "" : "bg-gray-100 text-gray-600"
                    }`} style={{
                      background: `${STATUS_COLORS[item.status]}22`,
                      color: STATUS_COLORS[item.status] || "#6b7280",
                    }}>
                      {item.status}
                    </span>
                    <p className="text-xs text-gray-400 mt-1">
                      {new Date(item.applied_at).toLocaleDateString("en-KE")}
                    </p>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
