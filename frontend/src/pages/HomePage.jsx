import React from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../hooks/useAuth";
import { ArrowRight, Search, GitCompare, MessageCircleHeart, Sparkles, ShieldCheck, Smartphone, TrendingUp } from "lucide-react";

const features = [
  { icon: Search, title: "Find a mobile", text: "Search current mobile listings by name or brand and open the model you want to explore." },
  { icon: MessageCircleHeart, title: "Understand customer feedback", text: "Read available feedback grouped into positive, negative, and neutral or mixed reviews." },
  { icon: GitCompare, title: "Compare two phones", text: "Review specifications and customer feedback side by side, then reveal seller prices when you need them." },
  { icon: Sparkles, title: "Get the key takeaways", text: "See a concise summary of the available feedback and common customer themes." },
];

export default function HomePage() {
  const { user } = useAuth();
  const exploreLink = user ? "/customer" : "/login?next=%2Fcustomer";
  const compareLink = user ? "/customer/compare" : "/login?next=%2Fcustomer%2Fcompare";
  return (
    <div className="min-h-screen">
      <section className="relative isolate overflow-hidden bg-gradient-to-br from-indigo-50 via-white to-sky-50">
        <div className="absolute inset-0 -z-10 bg-[radial-gradient(ellipse_at_75%_10%,rgba(99,102,241,.12),transparent_40%),radial-gradient(ellipse_at_10%_90%,rgba(14,165,233,.10),transparent_45%)]" />
        <div className="mx-auto grid max-w-7xl items-center gap-12 px-5 py-16 sm:px-8 sm:py-24 lg:grid-cols-[1.05fr_.95fr] lg:py-28">
          <div className="max-w-2xl">
            <span className="inline-flex items-center gap-2 rounded-full border border-indigo-200 bg-white px-3 py-1.5 text-xs font-semibold text-indigo-700"><Smartphone className="h-3.5 w-3.5" /> MOBILE RESEARCH, MADE CLEAR</span>
            <h1 className="mt-6 text-4xl font-extrabold leading-tight tracking-tight text-slate-950 sm:text-5xl lg:text-6xl">Choose your next phone with <span className="text-indigo-600">more confidence.</span></h1>
            <p className="mt-5 max-w-xl text-base leading-7 text-slate-600 sm:text-lg">Explore mobile listings, see what customers like and report as problems, then compare two phones in one clear view.</p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link to={exploreLink} className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-5 py-3 text-sm font-bold text-white shadow-lg shadow-indigo-950/15 hover:bg-indigo-700">{user ? "Explore mobiles" : "Sign in to explore"} <ArrowRight className="h-4 w-4" /></Link>
              <Link to={compareLink} className="inline-flex items-center gap-2 rounded-xl border border-indigo-200 bg-white px-5 py-3 text-sm font-semibold text-indigo-700 hover:bg-indigo-50"><GitCompare className="h-4 w-4" /> Compare phones</Link>
            </div>
            <p className="mt-5 text-xs text-slate-500">ReviewIQ shows available information. Review coverage and specifications can vary by listing.</p>
          </div>
          <div className="relative mx-auto w-full max-w-lg">
            <div className="absolute -inset-6 rounded-[2rem] bg-indigo-500/15 blur-2xl" />
            <div className="relative rounded-[1.6rem] border border-slate-200 bg-white p-5 shadow-2xl shadow-indigo-950/10">
              <div className="flex items-center justify-between border-b border-slate-100 pb-4"><div><p className="text-xs font-medium text-slate-500">PHONE SNAPSHOT</p><h2 className="mt-1 text-lg font-bold text-slate-900">Customer feedback</h2></div><span className="rounded-full bg-indigo-50 px-3 py-1 text-xs font-semibold text-indigo-700">Live when available</span></div>
              <div className="mt-5 space-y-3">
                {[["😊", "Positive", "Camera, battery, and everyday use", "bg-emerald-400"], ["😟", "Negative", "Reported concerns and trade-offs", "bg-rose-400"], ["😐", "Neutral / Mixed", "Balanced or mixed experiences", "bg-slate-400"]].map(([emoji, label, detail, color]) => (
                  <div key={label} className="rounded-xl border border-slate-200 bg-slate-50 p-4">
                    <div className="flex items-center justify-between"><p className="font-semibold text-slate-900">{emoji} {label}</p><span className={`h-2 w-2 rounded-full ${color}`} /></div>
                    <p className="mt-1 text-xs text-slate-500">{detail}</p>
                  </div>
                ))}
              </div>
              <div className="mt-4 flex items-center gap-2 rounded-xl bg-indigo-50 p-3 text-xs text-indigo-800"><TrendingUp className="h-4 w-4 shrink-0" /> Review themes and summaries use the feedback available for the selected phone.</div>
            </div>
          </div>
        </div>
      </section>
      <section className="mx-auto max-w-7xl px-5 py-16 sm:px-8 lg:py-20">
        <div className="max-w-2xl"><p className="text-sm font-bold uppercase tracking-[.16em] text-indigo-600">What you can do</p><h2 className="mt-3 text-3xl font-extrabold tracking-tight text-slate-900 sm:text-4xl">Everything you need to compare with clarity.</h2><p className="mt-4 text-base leading-7 text-slate-600">One place to explore product details, customer feedback, and the differences between two phones.</p></div>
        <div className="mt-9 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {features.map(({ icon: Icon, title, text }, index) => <article key={title} className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm transition hover:-translate-y-1 hover:shadow-lg">
            <span className="flex h-11 w-11 items-center justify-center rounded-xl bg-indigo-50 text-indigo-700"><Icon className="h-5 w-5" /></span>
            <p className="mt-5 text-xs font-bold uppercase tracking-wider text-slate-400">0{index + 1}</p><h3 className="mt-1 text-base font-bold text-slate-900">{title}</h3><p className="mt-2 text-sm leading-6 text-slate-600">{text}</p>
          </article>)}
        </div>
      </section>
      <section className="mx-auto max-w-7xl px-5 pb-16 sm:px-8">
        <div className="flex flex-col gap-5 rounded-3xl bg-indigo-50 p-7 sm:flex-row sm:items-center sm:justify-between sm:p-10">
          <div><h2 className="text-2xl font-extrabold text-slate-900">Ready to find your next phone?</h2><p className="mt-2 max-w-2xl text-sm leading-6 text-slate-600">Search a model to explore its details and available customer feedback.</p></div>
          <Link to={exploreLink} className="inline-flex shrink-0 items-center justify-center gap-2 rounded-xl bg-indigo-600 px-5 py-3 text-sm font-bold text-white hover:bg-indigo-700">{user ? "Start exploring" : "Sign in to start"} <ArrowRight className="h-4 w-4" /></Link>
        </div>
      </section>
      <footer className="border-t border-slate-200 bg-white"><div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-5 py-5 text-xs text-slate-500 sm:px-8"><span className="font-semibold text-slate-700">ReviewIQ</span><span>Product data and review availability may vary by model and listing.</span></div></footer>
    </div>
  );
}
