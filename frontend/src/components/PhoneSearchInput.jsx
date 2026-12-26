import React, { useEffect, useRef, useState } from "react";
import api from "../services/api";
import { normalizePhoneQuery } from "./comparisonSearch";

const suggestionCache = new Map();

export default function PhoneSearchInput({ index, value, disabled, onChange }) {
  const [suggestions, setSuggestions] = useState([]);
  const selectedValue = useRef("");
  useEffect(() => {
    let active = true;
    setSuggestions([]);
    if (disabled || value.trim().length < 2 || selectedValue.current === value) return;
    const query = normalizePhoneQuery(value.trim());
    const cached = suggestionCache.get(query);
    if (cached) {
      setSuggestions(cached);
      return;
    }
    const timer = setTimeout(() => {
      api.get("/customer/live-products/search", { params: { q: query, gl: "in", hl: "en" } })
        .then(({ data }) => {
          const names = [...new Set((data.results || []).map((item) => item.title))].slice(0, 8);
          suggestionCache.set(query, names);
          if (active) setSuggestions(names);
        }).catch(() => {});
    }, 250);
    return () => { active = false; clearTimeout(timer); };
  }, [value, disabled]);
  return <div className="relative">
    <input type="search" role="combobox" aria-expanded={suggestions.length > 0} aria-controls={`phone-options-${index}`} required minLength={2} disabled={disabled}
      value={value} onChange={(event) => onChange(event.target.value)}
      placeholder={index === 0 ? "e.g. iPhone 17 Pro" : "e.g. Galaxy S26 Ultra"}
      className="w-full rounded-lg border border-slate-300 bg-white px-3 py-3 text-sm focus:border-indigo-500 focus:outline-none" />
    {suggestions.length > 0 && <div id={`phone-options-${index}`} role="listbox" className="absolute inset-x-0 top-full z-30 mt-1 max-h-72 overflow-y-auto rounded-xl border border-slate-200 bg-white p-1 shadow-xl">
      {suggestions.map((name) => <button type="button" role="option" aria-selected="false" key={name}
        onClick={() => { selectedValue.current = name; onChange(name); setSuggestions([]); }}
        className="block w-full rounded-lg px-3 py-2.5 text-left text-sm text-slate-800 hover:bg-indigo-50">
        {name}
      </button>)}
    </div>}
  </div>;
}
