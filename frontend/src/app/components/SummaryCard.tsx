"use client";

interface Summary {
  title: string;
  executive_summary: string;
  key_points: string[];
  tables_and_figures: { description: string; context: string }[];
  conclusions: string;
}

export default function SummaryCard({ summary }: { summary: Summary }) {
  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-bold text-gray-900">{summary.title}</h2>

      <section>
        <h3 className="text-sm font-semibold text-gray-500 uppercase tracking-wide mb-2">
          Executive Summary
        </h3>
        <p className="text-gray-700 leading-relaxed">
          {summary.executive_summary}
        </p>
      </section>

      <section>
        <h3 className="text-sm font-semibold text-gray-500 uppercase tracking-wide mb-2">
          Key Points
        </h3>
        <ul className="list-disc list-inside space-y-1 text-gray-700">
          {summary.key_points.map((point, i) => (
            <li key={i}>{point}</li>
          ))}
        </ul>
      </section>

      {summary.tables_and_figures.length > 0 && (
        <section>
          <h3 className="text-sm font-semibold text-gray-500 uppercase tracking-wide mb-2">
            Tables & Figures
          </h3>
          <div className="space-y-3">
            {summary.tables_and_figures.map((item, i) => (
              <div key={i} className="bg-gray-50 rounded-md p-3">
                <p className="font-medium text-gray-900">{item.description}</p>
                <p className="text-sm text-gray-600 mt-1">{item.context}</p>
              </div>
            ))}
          </div>
        </section>
      )}

      <section>
        <h3 className="text-sm font-semibold text-gray-500 uppercase tracking-wide mb-2">
          Conclusions
        </h3>
        <p className="text-gray-700 leading-relaxed">{summary.conclusions}</p>
      </section>
    </div>
  );
}
