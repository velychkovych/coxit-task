"use client";

import { useEffect, useState } from "react";
import Link from "next/link";

interface DocumentItem {
  id: string;
  filename: string;
  upload_date: string;
  status: string;
  page_count: number | null;
}

export default function HistoryList() {
  const [docs, setDocs] = useState<DocumentItem[]>([]);
  const [error, setError] = useState(false);

  useEffect(() => {
    fetch(`/api/documents`)
      .then((res) => {
        if (!res.ok) throw new Error();
        return res.json();
      })
      .then(setDocs)
      .catch(() => setError(true));
  }, []);

  if (error) {
    return (
      <p className="mt-10 text-sm text-gray-400 text-center">
        Could not load document history.
      </p>
    );
  }

  if (docs.length === 0) return null;

  return (
    <div className="mt-10">
      <h2 className="text-lg font-semibold text-gray-900 mb-4">
        Recent Documents
      </h2>
      <div className="space-y-2">
        {docs.map((doc) => (
          <Link
            key={doc.id}
            href={`/documents/${doc.id}`}
            className="flex items-center justify-between p-4 bg-white rounded-lg border border-gray-200 hover:border-gray-300 transition-colors"
          >
            <div>
              <p className="font-medium text-gray-900">{doc.filename}</p>
              <p className="text-sm text-gray-500">
                {new Date(doc.upload_date).toLocaleDateString()}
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
          </Link>
        ))}
      </div>
    </div>
  );
}
