import React from 'react';

function bold(text) {
  return text.split(/\*\*(.+?)\*\*/).map((part, i) => (i % 2 ? <strong key={i}>{part}</strong> : part));
}

/** Shows the Markdown subset used by briefs: headings, bullets, quotes and bold. */
export default function BriefView({ markdown }) {
  return (
    <div className="space-y-1.5 text-sm leading-relaxed text-navy-900 break-words">
      {markdown.split('\n').map((raw, i) => {
        const line = raw.trim();
        if (!line) return null;
        const heading = line.match(/^(#{1,6})\s+(.*)/);
        if (heading) {
          return heading[1].length === 1 ? (
            <h3 key={i} className="text-lg font-extrabold">
              {bold(heading[2])}
            </h3>
          ) : (
            <h4 key={i} className="pt-3 text-base font-bold text-teal-700">
              {bold(heading[2])}
            </h4>
          );
        }
        if (/^[-*] /.test(line)) {
          return (
            <p key={i} className="pl-5 relative before:content-['•'] before:absolute before:left-1 before:text-teal-600">
              {bold(line.slice(2))}
            </p>
          );
        }
        if (line.startsWith('>')) {
          return (
            <blockquote key={i} className="ml-5 pl-3 border-l-2 border-slate-200 text-navy-700">
              {bold(line.replace(/^>\s*/, ''))}
            </blockquote>
          );
        }
        return <p key={i}>{bold(line)}</p>;
      })}
    </div>
  );
}
