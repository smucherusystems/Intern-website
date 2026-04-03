import { useEffect, useState } from "react";
import api from "../services/api";
import { FileText, CreditCard, Eye, Building2 } from "lucide-react";

interface Application {
  id: number;
  student_id: number;
  company_id: number;
  company_name: string;
  company_category: string;
  status: string;
  email_sent: boolean;
  applied_at: string;
  updated_at: string;
  payment_status: string | null;
}

interface ApplicationDetail {
  id: number;
  company_name: string;
  company_email: string | null;
  company_category: string;
  company_location: string | null;
  company_contact_person: string | null;
  company_reporting_location: string | null;
  company_instructions: string | null;
  status: string;
  payment_status: string | null;
}

export default function Applications() {
  const [applications, setApplications] = useState<Application[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedApp, setSelectedApp] = useState<ApplicationDetail | null>(null);
  const [payingId, setPayingId] = useState<number | null>(null);
  const [phoneNumber, setPhoneNumber] = useState("");
  const [message, setMessage] = useState({ type: "", text: "" });

  useEffect(() => {
    api
      .get("/api/applications")
      .then((res) => setApplications(res.data))
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  const viewDetails = async (appId: number) => {
    try {
      const res = await api.get(`/api/applications/${appId}`);
      setSelectedApp(res.data);
    } catch {
      setMessage({ type: "error", text: "Failed to load details" });
    }
  };

  const handlePayment = async (applicationId: number) => {
    if (!phoneNumber) return;
    setMessage({ type: "", text: "" });
    try {
      await api.post("/api/payments/initiate", {
        application_id: applicationId,
        phone_number: phoneNumber,
      });
      setMessage({
        type: "success",
        text: "Payment initiated! Check your phone for M-Pesa prompt.",
      });
      setPayingId(null);
      setPhoneNumber("");
      // Refresh applications
      const res = await api.get("/api/applications");
      setApplications(res.data);
      if (selectedApp) {
        const detailRes = await api.get(`/api/applications/${selectedApp.id}`);
        setSelectedApp(detailRes.data);
      }
    } catch (err: unknown) {
      const error = err as { response?: { data?: { detail?: string } } };
      setMessage({
        type: "error",
        text: error.response?.data?.detail || "Payment failed",
      });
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
      <h1 className="text-2xl font-bold text-gray-900">My Applications</h1>

      {message.text && (
        <div
          className={`px-4 py-3 rounded-lg text-sm ${
            message.type === "success"
              ? "bg-green-50 text-green-700"
              : "bg-red-50 text-red-700"
          }`}
        >
          {message.text}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Applications List */}
        <div className="bg-white rounded-xl shadow-sm border">
          <div className="p-4 border-b">
            <h2 className="text-lg font-semibold">
              All Applications ({applications.length})
            </h2>
          </div>
          {applications.length === 0 ? (
            <div className="p-8 text-center text-gray-500">
              <FileText className="h-12 w-12 mx-auto mb-2 text-gray-300" />
              <p>No applications yet</p>
              <p className="text-sm mt-1">Browse companies to get started</p>
            </div>
          ) : (
            <div className="divide-y max-h-96 overflow-y-auto">
              {applications.map((app) => (
                <div
                  key={app.id}
                  onClick={() => viewDetails(app.id)}
                  className={`p-4 cursor-pointer hover:bg-gray-50 transition-colors ${
                    selectedApp?.id === app.id ? "bg-green-50" : ""
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <div>
                      <p className="font-medium">{app.company_name}</p>
                      <p className="text-sm text-gray-500">{app.company_category}</p>
                      <p className="text-xs text-gray-400 mt-1">
                        Applied: {new Date(app.applied_at).toLocaleDateString()}
                      </p>
                    </div>
                    <div className="flex flex-col items-end gap-1">
                      <span
                        className={`px-2.5 py-1 rounded-full text-xs font-medium capitalize ${statusColor(app.status)}`}
                      >
                        {app.status}
                      </span>
                      {app.email_sent && (
                        <span className="text-xs text-green-600">Email sent</span>
                      )}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Application Details */}
        <div className="bg-white rounded-xl shadow-sm border">
          <div className="p-4 border-b">
            <h2 className="text-lg font-semibold">Application Details</h2>
          </div>
          {selectedApp ? (
            <div className="p-4 space-y-4">
              <div className="flex items-center gap-3">
                <div className="bg-green-100 p-2 rounded-lg">
                  <Building2 className="h-6 w-6 text-green-700" />
                </div>
                <div>
                  <h3 className="font-semibold text-lg">{selectedApp.company_name}</h3>
                  <p className="text-sm text-gray-500">{selectedApp.company_category}</p>
                </div>
              </div>

              <div className="space-y-3">
                <div>
                  <span className="text-sm font-medium text-gray-500">Status</span>
                  <p>
                    <span
                      className={`px-2.5 py-1 rounded-full text-xs font-medium capitalize ${statusColor(selectedApp.status)}`}
                    >
                      {selectedApp.status}
                    </span>
                  </p>
                </div>

                {selectedApp.company_location && (
                  <div>
                    <span className="text-sm font-medium text-gray-500">Location</span>
                    <p className="text-sm">{selectedApp.company_location}</p>
                  </div>
                )}

                {selectedApp.status === "accepted" && (
                  <>
                    <div className="border-t pt-3">
                      <h4 className="font-semibold text-green-700 mb-2">
                        Company Details
                      </h4>

                      {selectedApp.payment_status === "completed" ? (
                        <div className="space-y-2 bg-green-50 p-3 rounded-lg">
                          <div>
                            <span className="text-xs font-medium text-gray-500">
                              Contact Person
                            </span>
                            <p className="text-sm font-medium">
                              {selectedApp.company_contact_person}
                            </p>
                          </div>
                          <div>
                            <span className="text-xs font-medium text-gray-500">
                              Email
                            </span>
                            <p className="text-sm">{selectedApp.company_email}</p>
                          </div>
                          <div>
                            <span className="text-xs font-medium text-gray-500">
                              Reporting Location
                            </span>
                            <p className="text-sm">
                              {selectedApp.company_reporting_location}
                            </p>
                          </div>
                          <div>
                            <span className="text-xs font-medium text-gray-500">
                              Instructions
                            </span>
                            <p className="text-sm">{selectedApp.company_instructions}</p>
                          </div>
                        </div>
                      ) : (
                        <div className="bg-yellow-50 border border-yellow-200 p-4 rounded-lg">
                          <p className="text-sm text-yellow-800 mb-3">
                            Pay the success fee (KES 500) to reveal full company details
                            including contact person, reporting location, and instructions.
                          </p>

                          {payingId === selectedApp.id ? (
                            <div className="space-y-3">
                              <input
                                type="tel"
                                value={phoneNumber}
                                onChange={(e) => setPhoneNumber(e.target.value)}
                                placeholder="M-Pesa number (e.g. 0712345678)"
                                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-green-500 outline-none text-sm"
                              />
                              <div className="flex gap-2">
                                <button
                                  onClick={() => handlePayment(selectedApp.id)}
                                  disabled={!phoneNumber}
                                  className="flex items-center gap-1 bg-green-700 text-white px-4 py-2 rounded-lg text-sm font-medium hover:bg-green-800 disabled:opacity-50"
                                >
                                  <CreditCard className="h-4 w-4" />
                                  Pay KES 500
                                </button>
                                <button
                                  onClick={() => setPayingId(null)}
                                  className="px-4 py-2 text-sm text-gray-600 hover:text-gray-800"
                                >
                                  Cancel
                                </button>
                              </div>
                            </div>
                          ) : (
                            <button
                              onClick={() => setPayingId(selectedApp.id)}
                              className="flex items-center gap-2 bg-green-700 text-white px-4 py-2 rounded-lg text-sm font-medium hover:bg-green-800"
                            >
                              <CreditCard className="h-4 w-4" />
                              Pay with M-Pesa
                            </button>
                          )}
                        </div>
                      )}
                    </div>
                  </>
                )}
              </div>
            </div>
          ) : (
            <div className="p-8 text-center text-gray-500">
              <Eye className="h-12 w-12 mx-auto mb-2 text-gray-300" />
              <p>Select an application to view details</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
