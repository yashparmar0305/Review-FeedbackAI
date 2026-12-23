import React, { useEffect, useState } from "react";
import api from "../services/api";
import { normalizePhoneQuery } from "./comparisonSearch";

export default function PhoneSearchInput({ index, value, disabled, onChange }) {
  const [suggestions, setSuggestions] = useState([]);
  useEffect(() => {
    let active = true;
    setSuggestions([]);
    if (disabled || value.trim().length < 3) return;
    const timer = setTimeout(() => {
      api.get("/customer/live-products/search", { params: { q: normalizePhoneQuery(value), gl: "in", hl: "en" } })
        .then(({ data }) => {
          if (active) setSuggestions([...new Set((data.results || []).map((item) => item.title))].slice(0, 6));
        }).catch(() => {});
    }, 600);
    return () => { active = false; clearTimeout(timer); };
  }, [value, disabled]);
  return <>
    <input type="search" list={`phone-options-${index}`} required minLength={2} disabled={disabled}
      value={value} onChange={(event) => onChange(event.target.value)}
      placeholder={index === 0 ? "e.g. iPhone 17 Pro" : "e.g. Galaxy S26 Ultra"}
      className="w-full rounded-lg border border-slate-300 bg-white px-3 py-3 text-sm focus:border-indigo-500 focus:outline-none" />
    <datalist id={`phone-options-${index}`}>{suggestions.map((name) => <option key={name} value={name} />)}</datalist>
  </>;
}
