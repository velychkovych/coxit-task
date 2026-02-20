"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import SummaryCard from "../../components/SummaryCard";

interface DocumentDetail {
  id: string;
  filename: string;
  upload_date: string;
  status: string;
  page_count: number | null;
  summary: string | null;
}

export default function DocumentPage() {
  const params = useParams();
  const [doc, setDoc] = useState<DocumentDetail | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    let timeoutId: ReturnType<typeof setTimeout>;

    async function poll() {
      try {
        const res = await fetch(`/api/documents/${params.id}`);
        if (!res.ok) throw new Error("Document not found");
        const data = await res.json();
        if (!cancelled) {
          setDoc(data);
          if (data.status === "processing") {
            timeoutId = setTimeout(poll, 2000);
          }
        }
      } catch {
        if (!cancelled) setError("Failed to load document");
      }
    }

    poll();
    return () => {
      cancelled = true;
      clearTimeout(timeoutId);
    };
  }, [params.id]);

  if (error) {
    return (
      <div className="text-center py-12">
        <p className="text-red-600">{error}</p>
        <Link href="/" className="text-blue-600 hover:underline mt-4 inline-block">
          Back to home
        </Link>
      </div>
    );
  }

  if (!doc) {
    return (
      <div className="text-center py-12">
        <div className="animate-spin inline-block w-8 h-8 border-2 border-gray-300 border-t-blue-500 rounded-full" />
        <p className="text-gray-500 mt-3">Loading...</p>
      </div>
    );
  }

  return (
    <div>
      <Link
        href="/"
        className="text-sm text-blue-600 hover:underline mb-6 inline-block"
      >
        &larr; Back to home
      </Link>

      <div className="bg-white rounded-lg border border-gray-200 p-6">
        <div className="flex items-center justify-between mb-6">
          <div>
            <p className="text-sm text-gray-500">{doc.filename}</p>
            <p className="text-xs text-gray-400">
              {new Date(doc.upload_date).toLocaleString()}
              {doc.page_count != null && ` · ${doc.page_count} pages`}
            </p>
          </div>
          <span
            className={`text-xs px-2 py-1 rounded-full ${
              doc.status === "completed"
                ? "bg-green-100 text-green-700"
                : doc.status === "processing"
                ? "bg-yellow-100 text-yellow-700"
                : "bg-red-100 text-red-700"
            }`}
          >
            {doc.status}
          </span>
        </div>

        {doc.status === "processing" && (
          <div className="text-center py-12">
            <div className="animate-spin inline-block w-8 h-8 border-2 border-gray-300 border-t-blue-500 rounded-full" />
            <p className="text-gray-500 mt-3">
              Processing your PDF... This may take a minute.
            </p>
          </div>
        )}

        {doc.status === "failed" && (
          <p className="text-red-600 text-center py-8">
            Failed to process this document. Please try uploading again.
          </p>
        )}

        {doc.status === "completed" && doc.summary && (() => {
          try {
            return <SummaryCard summary={JSON.parse(doc.summary)} />;
          } catch {
            return <p className="text-red-600 text-center py-8">Failed to parse summary data.</p>;
          }
        })()}
      </div>
    </div>
  );
}
