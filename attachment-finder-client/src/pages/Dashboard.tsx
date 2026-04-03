import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import api from "../services/api";
import { FileText, Building2, Send, CheckCircle } from "lucide-react";

interface Application {
  id: number;
  company_name: string;
  company_category: string;
  status: string;
  applied_at: string;
  payment_status: string | null;
}

interface Document {
  id: number;
  doc_type: string;
  filename: string;
}

interface Profile {
  full_name: string;
  course: string;
  institution: string;
}

export default function Dashboard() {
  const [applications, setApplications] = useState<Application[]>([]);
  const [documents, setDocuments] = useState<Document[]>([]);
  const [profile, setProfile] = useState<Profile | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      api.get("/api/applications").catch(() => ({ data: [] })),
      api.get("/api/students/documents").catch(() => ({ data: [] })),
      api.get("/api/students/profile").catch(() => ({ data: null })),
    ]).then(([appsRes, docsRes, profileRes]) => {
      setApplications(appsRes.data);
      setDocuments(docsRes.data);
      setProfile(profileRes.data);
      setLoading(false);
    });
  }, []);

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

  const profileComplete = profile?.full_name && profile?.course && profile?.institution;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">
          Welcome{profile?.full_name ? `, ${profile.full_name}` : ""}!
        </h1>
        <p className="text-gray-600 mt-1">
          {profile?.course ? `${profile.course} at ${profile.institution}` : "Complete your profile to get started"}
        </p>
      </div>

      {/* Quick Stats */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <div className="bg-white rounded-xl p-4 shadow-sm border">
          <div className="flex items-center gap-3">
            <div className="bg-blue-100 p-2 rounded-lg">
              <Send className="h-5 w-5 text-blue-700" />
            </div>
            <div>
              <p className="text-2xl font-bold">{applications.length}</p>
              <p className="text-sm text-gray-600">Applications</p>
            </div>
          </div>
        </div>
        <div className="bg-white rounded-xl p-4 shadow-sm border">
          <div className="flex items-center gap-3">
            <div className="bg-green-100 p-2 rounded-lg">
              <CheckCircle className="h-5 w-5 text-green-700" />
            </div>
            <div>
              <p className="text-2xl font-bold">
                {applications.filter((a) => a.status === "accepted").length}
              </p>
              <p className="text-sm text-gray-600">Accepted</p>
            </div>
          </div>
        </div>
        <div className="bg-white rounded-xl p-4 shadow-sm border">
          <div className="flex items-center gap-3">
            <div className="bg-purple-100 p-2 rounded-lg">
              <FileText className="h-5 w-5 text-purple-700" />
            </div>
            <div>
              <p className="text-2xl font-bold">{documents.length}</p>
              <p className="text-sm text-gray-600">Documents</p>
            </div>
          </div>
        </div>
        <div className="bg-white rounded-xl p-4 shadow-sm border">
          <div className="flex items-center gap-3">
            <div className="bg-orange-100 p-2 rounded-lg">
              <Building2 className="h-5 w-5 text-orange-700" />
            </div>
            <div>
              <p className="text-2xl font-bold">
                {applications.filter((a) => a.status === "shortlisted").length}
              </p>
              <p className="text-sm text-gray-600">Shortlisted</p>
            </div>
          </div>
        </div>
      </div>

      {/* Action Cards */}
      {!profileComplete && (
        <div className="bg-yellow-50 border border-yellow-200 rounded-xl p-4">
          <h3 className="font-semibold text-yellow-800">Complete Your Profile</h3>
          <p className="text-sm text-yellow-700 mt-1">
            Fill in your details before applying to companies.
          </p>
          <Link
            to="/profile"
            className="inline-block mt-2 text-sm bg-yellow-600 text-white px-4 py-1.5 rounded-lg hover:bg-yellow-700"
          >
            Go to Profile
          </Link>
        </div>
      )}

      {documents.length === 0 && (
        <div className="bg-blue-50 border border-blue-200 rounded-xl p-4">
          <h3 className="font-semibold text-blue-800">Upload Your Documents</h3>
          <p className="text-sm text-blue-700 mt-1">
            Upload your CV, transcripts, and certificates to include with applications.
          </p>
          <Link
            to="/documents"
            className="inline-block mt-2 text-sm bg-blue-600 text-white px-4 py-1.5 rounded-lg hover:bg-blue-700"
          >
            Upload Documents
          </Link>
        </div>
      )}

      {/* Recent Applications */}
      {applications.length > 0 && (
        <div className="bg-white rounded-xl shadow-sm border">
          <div className="p-4 border-b">
            <h2 className="text-lg font-semibold">Recent Applications</h2>
          </div>
          <div className="divide-y">
            {applications.slice(0, 5).map((app) => (
              <Link
                key={app.id}
                to={`/applications`}
                className="flex items-center justify-between p-4 hover:bg-gray-50 transition-colors"
              >
                <div>
                  <p className="font-medium">{app.company_name}</p>
                  <p className="text-sm text-gray-500">{app.company_category}</p>
                </div>
                <span
                  className={`px-2.5 py-1 rounded-full text-xs font-medium capitalize ${statusColor(app.status)}`}
                >
                  {app.status}
                </span>
              </Link>
            ))}
          </div>
        </div>
      )}

      {applications.length === 0 && profileComplete && documents.length > 0 && (
        <div className="bg-green-50 border border-green-200 rounded-xl p-4">
          <h3 className="font-semibold text-green-800">Ready to Apply!</h3>
          <p className="text-sm text-green-700 mt-1">
            Browse companies and send your applications.
          </p>
          <Link
            to="/companies"
            className="inline-block mt-2 text-sm bg-green-600 text-white px-4 py-1.5 rounded-lg hover:bg-green-700"
          >
            Browse Companies
          </Link>
        </div>
      )}
    </div>
  );
}
