import React from 'react';
import { AlertCircle, CheckCircle2, Info, X } from 'lucide-react';
import { useToast } from '../../context/ToastContext';

const STYLES = {
  success: 'bg-navy-900 text-white border-teal-500',
  error: 'bg-rose-900 text-white border-rose-400',
  info: 'bg-navy-800 text-white border-lime-400',
};

const ICONS = {
  success: CheckCircle2,
  error: AlertCircle,
  info: Info,
};

export default function ToastContainer() {
  const { toasts, removeToast } = useToast();
  if (!toasts.length) return null;

  return (
    <div className="fixed bottom-5 right-5 z-50 flex flex-col gap-2 max-w-sm w-full px-4 sm:px-0">
      {toasts.map((toast) => {
        const Icon = ICONS[toast.type] || Info;
        return (
          <div
            key={toast.id}
            className={`flex items-center justify-between gap-3 rounded-xl border-l-4 px-4 py-3 shadow-lg text-xs font-semibold ${
              STYLES[toast.type] || STYLES.info
            }`}
          >
            <div className="flex items-center gap-2">
              <Icon className="h-4 w-4 text-teal-400 shrink-0" />
              <span>{toast.message}</span>
            </div>
            <button
              type="button"
              onClick={() => removeToast(toast.id)}
              aria-label="Dismiss notification"
              className="text-slate-300 hover:text-white"
            >
              <X className="h-3.5 w-3.5" />
            </button>
          </div>
        );
      })}
    </div>
  );
}
