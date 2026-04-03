import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import api from "../services/api";
import { Building2, MapPin, Search, Send, Check } from "lucide-react";

interface Company {
  id: number;
  name: string;
  category: string;
  location: string;
  description: string;
  verified: boolean;
}

export default function Companies() {
  const [companies, setCompanies] = useState<Company[]>([]);
  const [categories, setCategories] = useState<string[]>([]);
  const [selectedCategory, setSelectedCategory] = useState("");
  const [searchTerm, setSearchTerm] = useState("");
  const [selectedCompanies, setSelectedCompanies] = useState<number[]>([]);
  const [loading, setLoading] = useState(true);
  const [applying, setApplying] = useState(false);
  const [message, setMessage] = useState({ type: "", text: "" });
  const navigate = useNavigate();

  useEffect(() => {
    Promise.all([
      api.get("/api/companies"),
      api.get("/api/companies/categories"),
    ]).then(([companiesRes, categoriesRes]) => {
      setCompanies(companiesRes.data);
      setCategories(categoriesRes.data);
      setLoading(false);
    });
  }, []);

  const filteredCompanies = companies.filter((c) => {
    const matchesCategory = !selectedCategory || c.category === selectedCategory;
    const matchesSearch =
      !searchTerm ||
      c.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
      c.description.toLowerCase().includes(searchTerm.toLowerCase());
    return matchesCategory && matchesSearch;
  });

  const toggleSelection = (id: number) => {
    setSelectedCompanies((prev) =>
      prev.includes(id) ? prev.filter((i) => i !== id) : [...prev, id]
    );
  };

  const handleApply = async () => {
    if (selectedCompanies.length === 0) return;
    setApplying(true);
    setMessage({ type: "", text: "" });
    try {
      const res = await api.post("/api/applications", {
        company_ids: selectedCompanies,
      });
      const count = res.data.length;
      setMessage({
        type: "success",
        text: `Successfully applied to ${count} compan${count === 1 ? "y" : "ies"}!`,
      });
      setSelectedCompanies([]);
      setTimeout(() => navigate("/applications"), 2000);
    } catch (err: unknown) {
      const error = err as { response?: { data?: { detail?: string } } };
      setMessage({
        type: "error",
        text: error.response?.data?.detail || "Failed to submit applications",
      });
    } finally {
      setApplying(false);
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
        <h1 className="text-2xl font-bold text-gray-900">Browse Companies</h1>
        {selectedCompanies.length > 0 && (
          <button
            onClick={handleApply}
            disabled={applying}
            className="flex items-center gap-2 bg-green-700 text-white px-6 py-2.5 rounded-lg font-medium hover:bg-green-800 transition-colors disabled:opacity-50"
          >
            <Send className="h-4 w-4" />
            {applying
              ? "Applying..."
              : `Apply to ${selectedCompanies.length} compan${selectedCompanies.length === 1 ? "y" : "ies"}`}
          </button>
        )}
      </div>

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

      {/* Filters */}
      <div className="flex flex-col sm:flex-row gap-3">
        <div className="relative flex-1">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-gray-400" />
          <input
            type="text"
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            placeholder="Search companies..."
            className="w-full pl-10 pr-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-green-500 focus:border-transparent outline-none"
          />
        </div>
        <select
          value={selectedCategory}
          onChange={(e) => setSelectedCategory(e.target.value)}
          className="px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-green-500 focus:border-transparent outline-none"
        >
          <option value="">All Categories</option>
          {categories.map((cat) => (
            <option key={cat} value={cat}>
              {cat}
            </option>
          ))}
        </select>
      </div>

      {/* Company Grid */}
      {filteredCompanies.length === 0 ? (
        <div className="text-center py-12 text-gray-500">
          <Building2 className="h-12 w-12 mx-auto mb-2 text-gray-300" />
          <p>No companies found</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {filteredCompanies.map((company) => {
            const isSelected = selectedCompanies.includes(company.id);
            return (
              <div
                key={company.id}
                onClick={() => toggleSelection(company.id)}
                className={`bg-white rounded-xl shadow-sm border-2 p-5 cursor-pointer transition-all hover:shadow-md ${
                  isSelected
                    ? "border-green-500 bg-green-50"
                    : "border-transparent hover:border-gray-200"
                }`}
              >
                <div className="flex items-start justify-between mb-3">
                  <div className="flex items-center gap-2">
                    <div className="bg-green-100 p-2 rounded-lg">
                      <Building2 className="h-5 w-5 text-green-700" />
                    </div>
                    <div>
                      <h3 className="font-semibold text-gray-900">{company.name}</h3>
                      <span className="text-xs bg-gray-100 text-gray-600 px-2 py-0.5 rounded-full">
                        {company.category}
                      </span>
                    </div>
                  </div>
                  {isSelected && (
                    <div className="bg-green-500 rounded-full p-1">
                      <Check className="h-4 w-4 text-white" />
                    </div>
                  )}
                </div>
                {company.location && (
                  <div className="flex items-center gap-1 text-sm text-gray-500 mb-2">
                    <MapPin className="h-3.5 w-3.5" />
                    {company.location}
                  </div>
                )}
                <p className="text-sm text-gray-600 line-clamp-2">{company.description}</p>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
