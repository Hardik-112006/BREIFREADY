import React from 'react';

const VARIANTS = {
  primary: 'bg-teal-500 text-navy-950 hover:bg-teal-400 font-bold',
  secondary: 'bg-navy-900 text-white hover:bg-navy-800 font-semibold',
  accent: 'bg-lime-400 text-navy-950 hover:bg-lime-500 font-bold',
  outline: 'border border-slate-300 bg-white text-navy-900 hover:bg-cream-50 font-semibold',
  danger: 'bg-rose-600 text-white hover:bg-rose-700 font-semibold',
};

export default function Button({
  variant = 'primary',
  type = 'button',
  className = '',
  disabled = false,
  children,
  ...props
}) {
  return (
    <button
      type={type}
      disabled={disabled}
      className={`inline-flex items-center justify-center gap-2 px-4 py-2 rounded-xl text-sm transition disabled:opacity-50 disabled:cursor-not-allowed ${
        VARIANTS[variant] || VARIANTS.primary
      } ${className}`}
      {...props}
    >
      {children}
    </button>
  );
}
