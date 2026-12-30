import React from 'react';
import { Copy, MessageCircle } from 'lucide-react';
import { useToast } from '../context/ToastContext';
import Button from './ui/Button';

export default function ShareLink({ url, label, message }) {
  const { addToast } = useToast();

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(url);
      addToast('Link copied.');
    } catch {
      addToast('Copy failed. Select the link and copy it yourself.', 'error');
    }
  };

  return (
    <div className="space-y-2">
      <input
        readOnly
        value={url}
        aria-label={label}
        onFocus={(e) => e.target.select()}
        className="w-full rounded-lg border border-slate-300 bg-cream-50 px-3 py-2 text-xs"
      />
      <div className="flex flex-wrap gap-2">
        <Button variant="secondary" onClick={copy}>
          <Copy className="h-4 w-4" /> Copy link
        </Button>
        <a
          href={`https://wa.me/?text=${encodeURIComponent(`${message} ${url}`)}`}
          target="_blank"
          rel="noreferrer"
          className="inline-flex items-center gap-2 px-4 py-2 rounded-xl text-sm font-semibold border border-slate-300 bg-white text-navy-900 hover:bg-cream-50"
        >
          <MessageCircle className="h-4 w-4" /> WhatsApp
        </a>
      </div>
    </div>
  );
}
