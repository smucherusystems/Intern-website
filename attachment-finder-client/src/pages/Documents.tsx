import { useEffect, useState } from "react";
import api from "../services/api";
import { Upload, Trash2, FileText, File } from "lucide-react";

interface Document {
  id: number;
  student_id: number;
  doc_type: string;
  filename: string;
  uploaded_at: string;
}

const DOC_TYPES = [
  { value: "cv", label: "CV / Resume" },
  { value: "transcript", label: "Academic Transcript" },
  { value: "certificate", label: "Certificate" },
];

export default function Documents() {
  const [documents, setDocuments] = useState<Document[]>([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [selectedType, setSelectedType] = useState("cv");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [message, setMessage] = useState({ type: "", text: "" });

  const fetchDocuments = async () => {
    try {
      const res = await api.get("/api/students/documents");
      setDocuments(res.data);
    } catch {
      // ignore
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDocuments();
  }, []);

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedFile) return;

    setUploading(true);
    setMessage({ type: "", text: "" });

    const formData = new FormData();
    formData.append("file", selectedFile);
    formData.append("doc_type", selectedType);

    try {
      await api.post("/api/students/documents", formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      setMessage({ type: "success", text: "Document uploaded successfully!" });
      setSelectedFile(null);
      fetchDocuments();
    } catch (err: unknown) {
      const error = err as { response?: { data?: { detail?: string } } };
      setMessage({
        type: "error",
        text: error.response?.data?.detail || "Upload failed",
      });
    } finally {
      setUploading(false);
    }
  };

  const handleDelete = async (docId: number) => {
    if (!confirm("Are you sure you want to delete this document?")) return;
    try {
      await api.delete(`/api/students/documents/${docId}`);
      setDocuments(documents.filter((d) => d.id !== docId));
      setMessage({ type: "success", text: "Document deleted" });
    } catch {
      setMessage({ type: "error", text: "Failed to delete document" });
    }
  };

  const docTypeLabel = (type: string) =>
    DOC_TYPES.find((d) => d.value === type)?.label || type;

  const docTypeIcon = (type: string) => {
    if (type === "cv") return <FileText className="h-5 w-5 text-blue-600" />;
    if (type === "transcript") return <File className="h-5 w-5 text-purple-600" />;
    return <File className="h-5 w-5 text-orange-600" />;
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-green-700" />
      </div>
    );
  }

  return (
    <div className="max-w-2xl mx-auto space-y-6">
      <h1 className="text-2xl font-bold text-gray-900">My Documents</h1>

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

      {/* Upload Form */}
      <div className="bg-white rounded-xl shadow-sm border p-6">
        <h2 className="text-lg font-semibold mb-4">Upload Document</h2>
        <form onSubmit={handleUpload} className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Document Type
            </label>
            <select
              value={selectedType}
              onChange={(e) => setSelectedType(e.target.value)}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-green-500 focus:border-transparent outline-none"
            >
              {DOC_TYPES.map((dt) => (
                <option key={dt.value} value={dt.value}>
                  {dt.label}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">File</label>
            <div className="border-2 border-dashed border-gray-300 rounded-lg p-6 text-center hover:border-green-400 transition-colors">
              <input
                type="file"
                onChange={(e) => setSelectedFile(e.target.files?.[0] || null)}
                accept=".pdf,.doc,.docx,.jpg,.jpeg,.png"
                className="hidden"
                id="file-upload"
              />
              <label htmlFor="file-upload" className="cursor-pointer">
                <Upload className="h-8 w-8 text-gray-400 mx-auto mb-2" />
                <p className="text-sm text-gray-600">
                  {selectedFile
                    ? selectedFile.name
                    : "Click to select file (PDF, DOC, DOCX, JPG, PNG)"}
                </p>
                <p className="text-xs text-gray-400 mt-1">Max 10MB</p>
              </label>
            </div>
          </div>

          <button
            type="submit"
            disabled={!selectedFile || uploading}
            className="flex items-center gap-2 bg-green-700 text-white px-6 py-2.5 rounded-lg font-medium hover:bg-green-800 transition-colors disabled:opacity-50"
          >
            <Upload className="h-4 w-4" />
            {uploading ? "Uploading..." : "Upload"}
          </button>
        </form>
      </div>

      {/* Documents List */}
      <div className="bg-white rounded-xl shadow-sm border">
        <div className="p-4 border-b">
          <h2 className="text-lg font-semibold">Uploaded Documents</h2>
        </div>
        {documents.length === 0 ? (
          <div className="p-8 text-center text-gray-500">
            <FileText className="h-12 w-12 text-gray-300 mx-auto mb-2" />
            <p>No documents uploaded yet</p>
          </div>
        ) : (
          <div className="divide-y">
            {documents.map((doc) => (
              <div
                key={doc.id}
                className="flex items-center justify-between p-4"
              >
                <div className="flex items-center gap-3">
                  {docTypeIcon(doc.doc_type)}
                  <div>
                    <p className="font-medium text-sm">{doc.filename}</p>
                    <p className="text-xs text-gray-500">
                      {docTypeLabel(doc.doc_type)}
                    </p>
                  </div>
                </div>
                <button
                  onClick={() => handleDelete(doc.id)}
                  className="text-red-500 hover:text-red-700 p-1"
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
