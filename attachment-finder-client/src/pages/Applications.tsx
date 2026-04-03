import { useEffect, useState, useCallback } from "react";
import api from "../services/api";
import {
  CreditCard, Eye, Building2, CheckCircle,
  Clock, Mail, AlertCircle, Lock, Unlock, ChevronRight, RefreshCw,
} from "lucide-react";

interface Application {
  id: number;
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
  email_sent: boolean;
  applied_at: string;
  updated_at: string;
}

const STATUS_META: Record<string, { label: string; color: string; step: number }> = {
  sent: { label: "Sent", color: "bg-blue-100 text-blue-800", step: 1 },
  viewed: { label: "Viewed", color: "bg-yellow-100 text-yellow-800", step: 2 },
  responded: { label: "Responded", color: "bg-purple-100 text-purple-800", step: 3 },
  shortlisted: { label: "Shortlisted", color: "bg-orange-100 text-orange-800", step: 4 },
  accepted: { label: "Accepted", color: "bg-green-100 text-green-800", step: 5 },
  paid: { label: "Paid — Unlocked", color: "bg-emerald-100 text-emerald-800", step: 6 },
};

function StatusBadge({ status }: { status: string }) {
  const meta = STATUS_META[status] || { label: status, color: "bg-gray-100 text-gray-800", step: 0 };
  return (
    <span className={`inline-flex items-center px-2.5 py-1 rounded-full text-xs font-semibold ${meta.color}`}>
      {meta.label}
    </span>
  );
}

function LifecycleBar({ status }: { status: string }) {
  const stages = ["sent", "viewed", "responded", "shortlisted", "accepted", "paid"];
  const currentStep = STATUS_META[status]?.step ?? 1;
  return (
    <div className="flex items-start gap-0 w-full my-4">
      {stages.map((stage, i) => {
        const meta = STATUS_META[stage];
        const done = meta.step <= currentStep;
        const active = meta.step === currentStep;
        return (
          <div key={stage} className="flex items-center flex-1">
            <div className="flex flex-col items-center">
              <div className={`w-6 h-6 rounded-full flex items-center justify-center text-xs font-bold border-2 ${
                active ? "bg-green-700 border-green-700 text-white scale-110 shadow-md" :
                done ? "bg-green-600 border-green-600 text-white" :
                "bg-white border-gray-300 text-gray-400"
              }`}>
                {done && !active ? "✓" : i + 1}
              </div>
              <span className={`text-xs mt-1 hidden sm:block text-center leading-tight ${
                done ? "text-green-700 font-medium" : "text-gray-400"
              }`} style={{ fontSize: "10px" }}>
                {meta.label}
              </span>
            </div>
            {i < stages.length - 1 && (
              <div className={`h-1 flex-1 mx-0.5 rounded transition-colors ${
                STATUS_META[stages[i + 1]].step <= currentStep ? "bg-green-500" : "bg-gray-200"
              }`} />
            )}
          </div>
        );
      })}
    </div>
  );
}

export default function Applications() {
  const [applications, setApplications] = useState<Application[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedApp, setSelectedApp] = useState<ApplicationDetail | null>(null);
  const [payingId, setPayingId] = useState<number | null>(null);
  const [phoneNumber, setPhoneNumber] = useState("");
  const [paymentId, setPaymentId] = useState<number | null>(null);
  const [polling, setPolling] = useState(false);
  const [message, setMessage] = useState({ type: "", text: "" });

  const fetchApplications = useCallback(async () => {
    const res = await api.get("/api/applications");
    setApplications(res.data);
  }, []);

  useEffect(() => {
    fetchApplications().finally(() => setLoading(false));
  }, [fetchApplications]);

  const viewDetails = async (appId: number) => {
    try {
      const res = await api.get(`/api/applications/${appId}`);
      setSelectedApp(res.data);
    } catch {
      setMessage({ type: "error", text: "Failed to load application details" });
    }
  };

  const handlePayment = async (applicationId: number) => {
    if (!phoneNumber) return;
    setMessage({ type: "", text: "" });
    try {
      const res = await api.post("/api/payments/initiate", {
        application_id: applicationId,
        phone_number: phoneNumber,
      });
      const pid: number = res.data.id;
      const isPending: boolean = res.data.status === "pending";

      if (isPending) {
        setMessage({
          type: "info",
          text: "M-Pesa prompt sent to your phone. Please enter your PIN.",
        });
        setPaymentId(pid);
        setPolling(true);
      } else {
        setMessage({ type: "success", text: "Payment successful! Company details are now unlocked." });
        setPayingId(null);
        setPhoneNumber("");
        await fetchApplications();
        if (selectedApp) {
          const detailRes = await api.get(`/api/applications/${selectedApp.id}`);
          setSelectedApp(detailRes.data);
        }
      }
    } catch (err: unknown) {
      const error = err as { response?: { data?: { detail?: string } } };
      setMessage({ type: "error", text: error.response?.data?.detail || "Payment failed" });
    }
  };

  useEffect(() => {
    if (!polling || !paymentId) return;
    let attempts = 0;
    const interval = setInterval(async () => {
      attempts++;
      try {
        const res = await api.get(`/api/payments/status/${paymentId}`);
        const st: string = res.data.status;
        if (st === "completed") {
          clearInterval(interval);
          setPolling(false);
          setPaymentId(null);
          setPayingId(null);
          setPhoneNumber("");
          setMessage({ type: "success", text: "Payment confirmed! Company details are now unlocked." });
          await fetchApplications();
          if (selectedApp) {
            const dr = await api.get(`/api/applications/${selectedApp.id}`);
            setSelectedApp(dr.data);
          }
        } else if (st === "failed" || st === "cancelled") {
          clearInterval(interval);
          setPolling(false);
          setPaymentId(null);
          setMessage({ type: "error", text: "Payment failed or was cancelled. Please try again." });
        }
      } catch { /* ignore */ }
      if (attempts >= 20) {
        clearInterval(interval);
        setPolling(false);
        setMessage({ type: "info", text: "Payment is taking longer than expected. Refresh to check." });
      }
    }, 5000);
    return () => clearInterval(interval);
  }, [polling, paymentId, selectedApp, fetchApplications]);

  const isPaid = (app: ApplicationDetail) =>
    app.payment_status === "completed" || app.status === "paid";

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-green-700" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-gray-900">My Applications</h1>
        <button
          onClick={() => fetchApplications()}
          className="flex items-center gap-1.5 text-sm text-gray-500 hover:text-gray-700"
        >
          <RefreshCw className="h-4 w-4" />
          Refresh
        </button>
      </div>

      {message.text && (
        <div className={`px-4 py-3 rounded-lg text-sm flex items-start gap-2 ${
          message.type === "success" ? "bg-green-50 text-green-700" :
          message.type === "error" ? "bg-red-50 text-red-700" :
          "bg-blue-50 text-blue-700"
        }`}>
          {message.type === "success" ? <CheckCircle className="h-4 w-4 mt-0.5 flex-shrink-0" /> :
           message.type === "error" ? <AlertCircle className="h-4 w-4 mt-0.5 flex-shrink-0" /> :
           <Clock className="h-4 w-4 mt-0.5 flex-shrink-0" />}
          {message.text}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Application List */}
        <div className="bg-white rounded-xl shadow-sm border">
          <div className="p-4 border-b">
            <h2 className="text-lg font-semibold">All Applications ({applications.length})</h2>
          </div>
          {applications.length === 0 ? (
            <div className="p-8 text-center text-gray-500">
              <Building2 className="h-12 w-12 mx-auto mb-2 text-gray-300" />
              <p>No applications yet</p>
              <p className="text-sm mt-1">Browse companies to get started</p>
            </div>
          ) : (
            <div className="divide-y">
              {applications.map((app) => (
                <button
                  key={app.id}
                  onClick={() => viewDetails(app.id)}
                  className={`w-full text-left px-4 py-3 hover:bg-gray-50 transition-colors ${
                    selectedApp?.id === app.id ? "bg-green-50 border-l-4 border-green-600" : ""
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <div className="flex-1 min-w-0">
                      <p className="font-semibold text-gray-900 truncate">{app.company_name}</p>
                      <p className="text-xs text-gray-500">{app.company_category}</p>
                    </div>
                    <div className="flex items-center gap-2 flex-shrink-0">
                      <StatusBadge status={app.status} />
                      <ChevronRight className="h-4 w-4 text-gray-400" />
                    </div>
                  </div>
                  <div className="mt-1 text-xs text-gray-400">
                    {new Date(app.applied_at).toLocaleDateString("en-KE")}
                    {!app.email_sent && (
                      <span className="ml-2 text-orange-500">• Email not sent</span>
                    )}
                  </div>
                </button>
              ))}
            </div>
          )}
        </div>

        {/* Detail Panel */}
        <div className="bg-white rounded-xl shadow-sm border">
          {selectedApp ? (
            <div className="p-4 space-y-4">
              <div className="flex items-start justify-between">
                <div>
                  <h2 className="text-xl font-bold text-gray-900">{selectedApp.company_name}</h2>
                  <p className="text-sm text-gray-500">{selectedApp.company_category}</p>
                </div>
                <StatusBadge status={selectedApp.status} />
              </div>

              <LifecycleBar status={selectedApp.status} />

              <div className="grid grid-cols-2 gap-3 text-sm">
                <div className="bg-gray-50 rounded-lg p-3">
                  <p className="text-gray-500 text-xs">Applied</p>
                  <p className="font-medium">{new Date(selectedApp.applied_at).toLocaleDateString("en-KE")}</p>
                </div>
                <div className="bg-gray-50 rounded-lg p-3">
                  <p className="text-gray-500 text-xs">Last Updated</p>
                  <p className="font-medium">{new Date(selectedApp.updated_at).toLocaleDateString("en-KE")}</p>
                </div>
              </div>

              {/* Company Details — gated */}
              {(selectedApp.status === "accepted" || selectedApp.status === "paid") && (
                <div className="border rounded-lg overflow-hidden">
                  <div className={`px-4 py-2 flex items-center gap-2 ${isPaid(selectedApp) ? "bg-green-50" : "bg-amber-50"}`}>
                    {isPaid(selectedApp)
                      ? <Unlock className="h-4 w-4 text-green-700" />
                      : <Lock className="h-4 w-4 text-amber-700" />}
                    <span className={`text-sm font-semibold ${isPaid(selectedApp) ? "text-green-700" : "text-amber-700"}`}>
                      {isPaid(selectedApp) ? "Details Unlocked" : "Details Locked — Pay to Reveal"}
                    </span>
                  </div>
                  <div className="divide-y">
                    {[
                      { label: "Contact Email", value: selectedApp.company_email },
                      { label: "Contact Person", value: selectedApp.company_contact_person },
                      { label: "Reporting Location", value: selectedApp.company_reporting_location },
                      { label: "Instructions", value: selectedApp.company_instructions },
                    ].map(({ label, value }) => (
                      <div key={label} className="px-4 py-2.5">
                        <p className="text-xs text-gray-500">{label}</p>
                        <p className={`text-sm mt-0.5 ${value?.startsWith("🔒") ? "text-amber-600 italic" : "text-gray-900"}`}>
                          {value || "—"}
                        </p>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Payment prompt */}
              {selectedApp.status === "accepted" && !isPaid(selectedApp) && (
                <div className="bg-amber-50 border border-amber-200 rounded-lg p-4">
                  <div className="flex items-start gap-2 mb-3">
                    <CreditCard className="h-5 w-5 text-amber-700 flex-shrink-0 mt-0.5" />
                    <div>
                      <p className="font-semibold text-amber-800">You've been accepted!</p>
                      <p className="text-sm text-amber-700 mt-1">
                        Pay <strong>KES 500</strong> via M-Pesa to unlock the full company details.
                      </p>
                    </div>
                  </div>

                  {payingId === selectedApp.id ? (
                    <div className="space-y-2">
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
                          disabled={!phoneNumber || polling}
                          className="flex items-center gap-2 bg-green-700 text-white px-4 py-2 rounded-lg text-sm font-medium hover:bg-green-800 disabled:opacity-50 disabled:cursor-not-allowed"
                        >
                          {polling ? (
                            <>
                              <RefreshCw className="h-4 w-4 animate-spin" />
                              Awaiting payment...
                            </>
                          ) : (
                            <>
                              <CreditCard className="h-4 w-4" />
                              Pay KES 500
                            </>
                          )}
                        </button>
                        <button
                          onClick={() => { setPayingId(null); setPhoneNumber(""); }}
                          disabled={polling}
                          className="px-4 py-2 text-sm text-gray-600 hover:text-gray-800 disabled:opacity-50"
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

              {selectedApp.status === "paid" && (
                <div className="bg-green-50 border border-green-200 rounded-lg p-3 flex items-center gap-2">
                  <CheckCircle className="h-5 w-5 text-green-700" />
                  <p className="text-sm text-green-800 font-medium">
                    Payment confirmed — all details are visible above
                  </p>
                </div>
              )}

              {!["accepted", "paid"].includes(selectedApp.status) && (
                <div className="bg-blue-50 border border-blue-100 rounded-lg p-3">
                  <p className="text-sm text-blue-700">
                    {selectedApp.status === "sent" && "Your application has been sent. The company will review it soon."}
                    {selectedApp.status === "viewed" && "The company has viewed your application. Await their response."}
                    {selectedApp.status === "responded" && "The company has responded. Your status will be updated shortly."}
                    {selectedApp.status === "shortlisted" && "🎉 You have been shortlisted! Await the final acceptance decision."}
                  </p>
                </div>
              )}

              {!selectedApp.email_sent && (
                <div className="flex items-center gap-2 text-xs text-orange-600 bg-orange-50 px-3 py-2 rounded-lg">
                  <AlertCircle className="h-3.5 w-3.5" />
                  Application email could not be delivered automatically
                </div>
              )}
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
