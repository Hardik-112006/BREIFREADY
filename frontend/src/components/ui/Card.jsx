import React from 'react';

export default function Card({ title, subtitle, action, className = '', children }) {
  return (
    <section className={`rounded-2xl bg-white border border-slate-200 p-5 shadow-sm ${className}`}>
      {(title || subtitle || action) && (
        <div className="flex flex-wrap items-start justify-between gap-3 mb-4">
          <div>
            {title && <h2 className="text-base font-bold text-navy-900">{title}</h2>}
            {subtitle && <p className="text-xs text-navy-700/70 mt-0.5">{subtitle}</p>}
          </div>
          {action && <div>{action}</div>}
        </div>
      )}
      {children}
    </section>
  );
}
