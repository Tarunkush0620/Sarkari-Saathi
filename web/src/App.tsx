import { useEffect, useMemo, useState } from 'react';
import {
  ArrowRight,
  Award,
  BarChart3,
  BookOpen,
  CheckCircle2,
  ClipboardCheck,
  Copy,
  Download,
  ExternalLink,
  FileText,
  Filter,
  Landmark,
  Search,
  ShieldCheck,
  Sparkles,
  Users,
  X,
} from 'lucide-react';
import rawSchemes from './data/schemes.json';
import rawEval from './data/eval.json';
import type { EvalBundle, SchemeRecord } from './types';
import { HindiMarkdown } from './utils/markdown';
import { PROFILE_OPTIONS, clientFilterEligible, clientSearchSchemes } from './utils/search';

const SCHEMES = rawSchemes as SchemeRecord[];
const EVAL_DATA = rawEval as EvalBundle;

type MainTab = 'assistant' | 'eligibility' | 'evaluation' | 'methodology';
type SpotlightTab = 'guide' | 'facts' | 'compare';

const SAMPLE_QUERIES: Array<{ label: string; query: string }> = [
  { label: '🏠 झारखंड आवास', query: 'झारखंड में पक्का घर बनाने की योजना' },
  { label: '👷 मजदूर स्वास्थ्य / बीमा', query: 'निर्माण मजदूरों के लिए स्वास्थ्य या दुर्घटना सहायता योजना बताओ' },
  { label: '🎓 बेटियों की छात्रवृत्ति', query: 'बेटियों और छात्राओं की पढ़ाई के लिए छात्रवृत्ति' },
  { label: '👵 बुजुर्ग पेंशन', query: 'असंगठित क्षेत्र के लिए पेंशन या बीमा योजना' },
  { label: '💼 महिला उद्यम ऋण', query: 'महिलाओं को छोटा व्यापार शुरू करने के लिए लोन' },
  { label: '🏥 Delhi Hospital Aid', query: 'Delhi hospital treatment financial help' },
];

const CATEGORIES = [
  'All',
  'Social welfare',
  'Education',
  'Health',
  'Housing',
  'Women',
  'Business',
  'Skills',
  'Agriculture',
];

function downloadTextFile(filename: string, content: string): void {
  const blob = new Blob([content], { type: 'text/plain;charset=utf-8' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

export default function App() {
  const [activeTab, setActiveTab] = useState<MainTab>('assistant');
  const [showEnglish, setShowEnglish] = useState<boolean>(true);

  // Ask Assistant state
  const [query, setQuery] = useState<string>(SAMPLE_QUERIES[0].query);
  const [stateFilter, setStateFilter] = useState<string>('All');
  const [categoryFilter, setCategoryFilter] = useState<string>('All');
  const [matches, setMatches] = useState<SchemeRecord[]>(() =>
    clientSearchSchemes(SCHEMES, SAMPLE_QUERIES[0].query, 'All', 'All', 6),
  );
  const [selectedSlug, setSelectedSlug] = useState<string>(() => matches[0]?.slug ?? SCHEMES[0].slug);
  const [spotlightTab, setSpotlightTab] = useState<SpotlightTab>('guide');
  const [apiMode, setApiMode] = useState<'api' | 'local'>('local');
  const [copiedSlug, setCopiedSlug] = useState<string | null>(null);

  // Eligibility Finder state
  const [eligState, setEligState] = useState<string>('All');
  const [eligProfile, setEligProfile] = useState<string>(PROFILE_OPTIONS[0].label);
  const [bplOnly, setBplOnly] = useState<boolean>(false);
  const [disabilityOnly, setDisabilityOnly] = useState<boolean>(false);
  const [womenOnly, setWomenOnly] = useState<boolean>(false);
  const [modalScheme, setModalScheme] = useState<SchemeRecord | null>(null);

  // Evaluation Inspector state
  const curatedHindi = useMemo(() => SCHEMES.filter((s) => s.in_hindi_curated), []);
  const [inspectIndex, setInspectIndex] = useState<number>(0);

  const states = useMemo(
    () => ['All', ...Array.from(new Set(SCHEMES.map((s) => s.state).filter(Boolean))).sort()],
    [],
  );

  // Query Python TF-IDF backend when available, seamlessly falling back to client TS search
  useEffect(() => {
    const trimmed = query.trim();
    if (!trimmed) {
      setMatches([]);
      return;
    }

    let cancelled = false;
    const localResults = clientSearchSchemes(SCHEMES, trimmed, stateFilter, categoryFilter, 6);
    setMatches(localResults);
    if (localResults.length > 0) {
      setSelectedSlug(localResults[0].slug);
    }

    const isLocalHost =
      window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1';
    if (!isLocalHost) {
      setApiMode('local');
      return;
    }

    const params = new URLSearchParams({
      q: trimmed,
      state: stateFilter,
      category: categoryFilter,
      top_k: '6',
    });
    fetch(`/api/search?${params.toString()}`)
      .then((res) => {
        const ct = res.headers.get('content-type') ?? '';
        if (!res.ok || !ct.includes('application/json')) throw new Error('no-api');
        return res.json();
      })
      .then((data: { results?: SchemeRecord[] }) => {
        if (cancelled || !data.results) return;
        setApiMode('api');
        setMatches(data.results);
        if (data.results.length > 0) {
          setSelectedSlug(data.results[0].slug);
        }
      })
      .catch(() => {
        if (!cancelled) setApiMode('local');
      });

    return () => {
      cancelled = true;
    };
  }, [query, stateFilter, categoryFilter]);

  const activeScheme = useMemo(
    () => matches.find((m) => m.slug === selectedSlug) ?? matches[0] ?? SCHEMES[0],
    [matches, selectedSlug],
  );

  const eligibleSchemes = useMemo(
    () => clientFilterEligible(SCHEMES, eligState, eligProfile, bplOnly, disabilityOnly, womenOnly),
    [eligState, eligProfile, bplOnly, disabilityOnly, womenOnly],
  );

  const handleCopyGuide = async (rec: SchemeRecord) => {
    const txt = `${rec.scheme_name} (${rec.state})\n${rec.official_url}\n\n${rec.hi_completion_after || rec.hi_completion_before}`;
    try {
      await navigator.clipboard.writeText(txt);
      setCopiedSlug(rec.slug);
      setTimeout(() => setCopiedSlug(null), 2000);
    } catch {
      // Clipboard API unavailable
    }
  };

  const inspectedItem = curatedHindi[inspectIndex] ?? curatedHindi[0];

  return (
    <div className="min-h-screen bg-[#F6F8FB] text-slate-900">
      {/* Sticky Top Navbar */}
      <header className="sticky top-0 z-30 border-b border-slate-200/80 bg-white/90 backdrop-blur-md">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-teal-700 to-teal-900 text-white shadow-sm">
              <Landmark className="h-5 w-5" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <span className="text-[16px] font-extrabold tracking-tight text-slate-900">
                  Sarkari Saathi · सहायक-HI
                </span>
                <span className="hidden rounded-full border border-emerald-200 bg-emerald-50 px-2.5 py-0.5 text-[11px] font-semibold text-emerald-800 sm:inline-flex">
                  150/150 Hindi Active
                </span>
              </div>
              <p className="text-xs text-slate-500">
                Team Striver · Adaption Dataset Challenge 2026 ·{' '}
                {apiMode === 'api' ? 'TF-IDF Hybrid Engine' : 'Instant Client Engine'}
              </p>
            </div>
          </div>

          <nav className="flex flex-wrap items-center gap-1.5">
            {(
              [
                ['assistant', 'Ask Assistant', Search],
                ['eligibility', 'Eligibility Finder', Filter],
                ['evaluation', 'Before vs After', BarChart3],
                ['methodology', 'Methodology & Team', BookOpen],
              ] as const
            ).map(([id, label, Icon]) => {
              const isActive = activeTab === id;
              return (
                <button
                  key={id}
                  type="button"
                  onClick={() => setActiveTab(id)}
                  className={`inline-flex items-center gap-1.5 rounded-full px-3.5 py-1.5 text-[13px] font-semibold transition cursor-pointer ${
                    isActive
                      ? 'bg-teal-700 text-white shadow-sm'
                      : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900'
                  }`}
                >
                  <Icon className="h-3.5 w-3.5" />
                  <span>{label}</span>
                </button>
              );
            })}

            <button
              type="button"
              onClick={() => setShowEnglish((prev) => !prev)}
              className={`ml-1 inline-flex items-center gap-1.5 rounded-full border px-3 py-1.5 text-xs font-semibold transition cursor-pointer ${
                showEnglish
                  ? 'border-teal-200 bg-teal-50 text-teal-800'
                  : 'border-slate-200 bg-white text-slate-600'
              }`}
              title="Toggle English Reference Summary"
            >
              <span>{showEnglish ? 'EN Summary: ON' : 'EN Summary: OFF'}</span>
            </button>
          </nav>
        </div>
      </header>

      <main className="mx-auto max-w-7xl px-4 py-6 sm:px-6">
        {/* Compact Civic Hero Banner */}
        <section className="mb-6 overflow-hidden rounded-2xl border-b-4 border-amber-500 bg-gradient-to-br from-teal-800 via-teal-900 to-slate-900 p-6 text-white shadow-lg sm:p-7">
          <div className="flex flex-col justify-between gap-5 lg:flex-row lg:items-center">
            <div className="max-w-2xl">
              <div className="mb-2 inline-flex items-center gap-1.5 rounded-full border border-white/20 bg-white/10 px-3 py-1 text-xs font-semibold text-teal-100">
                <Sparkles className="h-3.5 w-3.5 text-amber-300" />
                <span>CC-BY-4.0 Grounded · Enhanced with Adaption Adaptive Data</span>
              </div>
              <h1 className="text-2xl font-extrabold tracking-tight sm:text-3xl">
                सरकारी योजनाओं की सटीक जानकारी, आपकी अपनी हिंदी भाषा में
              </h1>
              <p className="mt-2 text-sm leading-relaxed text-teal-100/90 sm:text-[15px]">
                Plain, citizen-ready eligibility, exact rupee benefits, required documents, and step-by-step
                application guidance across 150 Indian Central &amp; State welfare schemes.
              </p>
            </div>

            <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-4 lg:grid-cols-2">
              <div className="rounded-xl border border-white/15 bg-white/10 px-3.5 py-2.5 backdrop-blur-sm">
                <div className="text-[11px] font-medium text-teal-200">Track A (50 HI)</div>
                <div className="text-lg font-extrabold text-white">6.0 → 7.9</div>
                <div className="text-[11px] font-semibold text-amber-300">+31.7% Adaption Gain</div>
              </div>
              <div className="rounded-xl border border-white/15 bg-white/10 px-3.5 py-2.5 backdrop-blur-sm">
                <div className="text-[11px] font-medium text-teal-200">Track B (150→300)</div>
                <div className="text-lg font-extrabold text-white">4.0 → 8.5</div>
                <div className="text-[11px] font-semibold text-amber-300">+112.5% Adaption Gain</div>
              </div>
              <div className="rounded-xl border border-white/15 bg-white/10 px-3.5 py-2.5 backdrop-blur-sm">
                <div className="text-[11px] font-medium text-teal-200">Completeness</div>
                <div className="text-lg font-extrabold text-white">41.6 → 99.6%</div>
                <div className="text-[11px] font-semibold text-emerald-300">92.1% Numeric Fidelity</div>
              </div>
              <div className="rounded-xl border border-white/15 bg-white/10 px-3.5 py-2.5 backdrop-blur-sm">
                <div className="text-[11px] font-medium text-teal-200">15-Query Eval</div>
                <div className="text-lg font-extrabold text-white">100.0%</div>
                <div className="text-[11px] font-semibold text-emerald-300">Recall@1 · 0 Token Leaks</div>
              </div>
            </div>
          </div>
        </section>

        {/* TAB 1: ASK ASSISTANT */}
        {activeTab === 'assistant' && (
          <div className="space-y-5">
            {/* Search & Filters Card */}
            <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm sm:p-5">
              <div className="grid grid-cols-1 gap-3 md:grid-cols-12">
                <div className="relative md:col-span-6">
                  <Search className="pointer-events-none absolute top-1/2 left-3.5 h-4 w-4 -translate-y-1/2 text-slate-400" />
                  <input
                    type="text"
                    value={query}
                    onChange={(e) => setQuery(e.target.value)}
                    placeholder="अपना प्रश्न हिंदी, Hinglish या English में लिखें..."
                    className="w-full rounded-xl border border-slate-300 bg-slate-50 py-2.5 pr-4 pl-10 text-sm text-slate-900 placeholder-slate-400 transition focus:border-teal-600 focus:bg-white focus:ring-2 focus:ring-teal-600/20 focus:outline-none"
                  />
                </div>
                <div className="md:col-span-3">
                  <select
                    value={stateFilter}
                    onChange={(e) => setStateFilter(e.target.value)}
                    aria-label="Filter by State or Union Territory"
                    className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3 py-2.5 text-sm text-slate-800 focus:border-teal-600 focus:bg-white focus:outline-none"
                  >
                    {states.map((s) => (
                      <option key={s} value={s}>
                        {s === 'All' ? 'राज्य: सभी (All States)' : s}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="md:col-span-3">
                  <select
                    value={categoryFilter}
                    onChange={(e) => setCategoryFilter(e.target.value)}
                    aria-label="Filter by Scheme Category"
                    className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3 py-2.5 text-sm text-slate-800 focus:border-teal-600 focus:bg-white focus:outline-none"
                  >
                    {CATEGORIES.map((c) => (
                      <option key={c} value={c}>
                        {c === 'All' ? 'श्रेणी: सभी (All Categories)' : c}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="mt-3 flex flex-wrap items-center gap-2">
                <span className="text-xs font-semibold text-slate-500">उदाहरण प्रश्न:</span>
                {SAMPLE_QUERIES.map((sample) => {
                  const selected = query === sample.query;
                  return (
                    <button
                      key={sample.label}
                      type="button"
                      onClick={() => {
                        setQuery(sample.query);
                        setSpotlightTab('guide');
                      }}
                      className={`rounded-full border px-3 py-1 text-xs font-medium transition cursor-pointer ${
                        selected
                          ? 'border-teal-600 bg-teal-50 text-teal-800'
                          : 'border-slate-200 bg-slate-50 text-slate-700 hover:border-teal-400 hover:bg-teal-50/50'
                      }`}
                    >
                      {sample.label}
                    </button>
                  );
                })}
              </div>
            </div>

            {matches.length === 0 ? (
              <div className="rounded-2xl border border-amber-200 bg-amber-50 p-6 text-center text-sm text-amber-900">
                कोई मेल खाती योजना नहीं मिली। कृपया राज्य/श्रेणी फ़िल्टर बदलें या सरल शब्दों में पूछें।
              </div>
            ) : (
              <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
                {/* Left 8 Cols: Active Spotlight Card */}
                <div className="lg:col-span-8">
                  <div className="rounded-2xl border border-slate-200 bg-white shadow-sm">
                    {/* Card Header */}
                    <div className="border-b border-slate-100 p-5 sm:p-6">
                      <div className="mb-2.5 flex flex-wrap items-center gap-2">
                        <span className="rounded-full border border-emerald-200 bg-emerald-50 px-2.5 py-0.5 text-xs font-semibold text-emerald-800">
                          📍 {activeScheme.state}
                        </span>
                        <span className="rounded-full border border-blue-200 bg-blue-50 px-2.5 py-0.5 text-xs font-semibold text-blue-800">
                          🏷️ {activeScheme.category.split(',')[0].trim()}
                        </span>
                        <span className="rounded-full border border-amber-200 bg-amber-50 px-2.5 py-0.5 text-xs font-semibold text-amber-800">
                          ✨ {activeScheme.hindi_source}
                        </span>
                      </div>

                      <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-start">
                        <h2 className="text-xl font-bold leading-snug text-slate-900">
                          {activeScheme.scheme_name}
                        </h2>
                        <div className="flex shrink-0 flex-wrap gap-2">
                          <button
                            type="button"
                            onClick={() => handleCopyGuide(activeScheme)}
                            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-100 cursor-pointer"
                          >
                            {copiedSlug === activeScheme.slug ? (
                              <>
                                <ClipboardCheck className="h-3.5 w-3.5 text-emerald-600" />
                                <span>Copied</span>
                              </>
                            ) : (
                              <>
                                <Copy className="h-3.5 w-3.5" />
                                <span>Copy</span>
                              </>
                            )}
                          </button>
                          <button
                            type="button"
                            onClick={() =>
                              downloadTextFile(
                                `${activeScheme.slug}_sahayak_hi.txt`,
                                `${activeScheme.scheme_name} (${activeScheme.state})\nPortal: ${activeScheme.official_url}\n\n${activeScheme.hi_completion_after || activeScheme.hi_completion_before}`,
                              )
                            }
                            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-100 cursor-pointer"
                          >
                            <Download className="h-3.5 w-3.5" />
                            <span>Save .txt</span>
                          </button>
                          {activeScheme.official_url && (
                            <a
                              href={activeScheme.official_url}
                              target="_blank"
                              rel="noreferrer"
                              className="inline-flex items-center gap-1.5 rounded-lg bg-teal-700 px-3 py-1.5 text-xs font-semibold text-white hover:bg-teal-800"
                            >
                              <span>Official Portal</span>
                              <ExternalLink className="h-3.5 w-3.5" />
                            </a>
                          )}
                        </div>
                      </div>

                      {showEnglish && activeScheme.en_completion && (
                        <div className="mt-3 rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2.5 text-[13px] leading-relaxed text-slate-600">
                          <span className="font-semibold text-slate-800">English Summary: </span>
                          {activeScheme.en_completion}
                        </div>
                      )}

                      {/* Internal Spotlight Tabs */}
                      <div className="mt-4 flex flex-wrap gap-2">
                        {(
                          [
                            ['guide', '✨ हिंदी मार्गदर्शिका (Hindi Guide)'],
                            ['facts', '📋 पात्रता व दस्तावेज़ (Quick Facts)'],
                            ['compare', '⚖️ Before vs After'],
                          ] as const
                        ).map(([tid, tlabel]) => (
                          <button
                            key={tid}
                            type="button"
                            onClick={() => setSpotlightTab(tid)}
                            className={`rounded-lg px-3.5 py-1.5 text-xs font-semibold transition cursor-pointer ${
                              spotlightTab === tid
                                ? 'bg-slate-900 text-white'
                                : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
                            }`}
                          >
                            {tlabel}
                          </button>
                        ))}
                      </div>
                    </div>

                    {/* Tab Body */}
                    <div className="p-5 sm:p-6">
                      {spotlightTab === 'guide' && (
                        <HindiMarkdown
                          content={
                            activeScheme.hi_completion_after ||
                            activeScheme.hi_completion_before ||
                            activeScheme.en_completion
                          }
                        />
                      )}

                      {spotlightTab === 'facts' && (
                        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                          <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
                            <div className="mb-1.5 text-xs font-bold uppercase tracking-wider text-teal-700">
                              पात्रता · Eligibility
                            </div>
                            <p className="text-[13.5px] leading-relaxed text-slate-700 whitespace-pre-line">
                              {activeScheme.eligibility_text || 'See official portal'}
                            </p>
                          </div>
                          <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
                            <div className="mb-1.5 text-xs font-bold uppercase tracking-wider text-teal-700">
                              लाभ · Benefits
                            </div>
                            <p className="text-[13.5px] leading-relaxed text-slate-700 whitespace-pre-line">
                              {activeScheme.benefits || 'See official portal'}
                            </p>
                          </div>
                          <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
                            <div className="mb-1.5 text-xs font-bold uppercase tracking-wider text-teal-700">
                              आवश्यक दस्तावेज़ · Documents
                            </div>
                            <p className="text-[13.5px] leading-relaxed text-slate-700 whitespace-pre-line">
                              {activeScheme.documents_required || 'See official portal'}
                            </p>
                          </div>
                          <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
                            <div className="mb-1.5 text-xs font-bold uppercase tracking-wider text-teal-700">
                              आवेदन प्रक्रिया · How to Apply
                            </div>
                            <p className="text-[13.5px] leading-relaxed text-slate-700 whitespace-pre-line">
                              {activeScheme.application_process || 'See official portal'}
                            </p>
                          </div>
                        </div>
                      )}

                      {spotlightTab === 'compare' && (
                        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                          <div className="rounded-xl border border-rose-200 bg-rose-50/70 p-4">
                            <div className="mb-2 flex items-center justify-between">
                              <span className="text-xs font-bold uppercase tracking-wider text-rose-800">
                                Before · Terse Seed Baseline
                              </span>
                              <span className="rounded-full bg-rose-100 px-2 py-0.5 text-[11px] font-semibold text-rose-800">
                                Unstructured
                              </span>
                            </div>
                            <p className="text-sm leading-relaxed text-rose-950">
                              {activeScheme.hi_completion_before || activeScheme.en_completion}
                            </p>
                          </div>
                          <div className="rounded-xl border border-emerald-200 bg-emerald-50/70 p-4">
                            <div className="mb-2 flex items-center justify-between">
                              <span className="text-xs font-bold uppercase tracking-wider text-emerald-800">
                                After · Adaption Enhanced
                              </span>
                              <span className="rounded-full bg-emerald-100 px-2 py-0.5 text-[11px] font-semibold text-emerald-800">
                                Citizen-Ready
                              </span>
                            </div>
                            <div className="max-h-96 overflow-y-auto pr-1 text-sm">
                              <HindiMarkdown content={activeScheme.hi_completion_after} />
                            </div>
                          </div>
                        </div>
                      )}
                    </div>
                  </div>
                </div>

                {/* Right 4 Cols: Ranked Top Matches List */}
                <div className="lg:col-span-4">
                  <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
                    <div className="mb-3 flex items-center justify-between">
                      <h3 className="text-sm font-bold text-slate-900">
                        संबंधित योजनाएं ({matches.length})
                      </h3>
                      <span className="text-[11px] font-medium text-slate-500">Click to inspect</span>
                    </div>
                    <div className="space-y-2.5">
                      {matches.map((rec, idx) => {
                        const isSelected = rec.slug === activeScheme.slug;
                        return (
                          <button
                            key={rec.slug}
                            type="button"
                            onClick={() => setSelectedSlug(rec.slug)}
                            className={`w-full rounded-xl border p-3.5 text-left transition cursor-pointer ${
                              isSelected
                                ? 'border-teal-600 bg-teal-50/80 ring-1 ring-teal-600'
                                : 'border-slate-200 bg-white hover:border-teal-300 hover:bg-slate-50'
                            }`}
                          >
                            <div className="mb-1 flex items-center justify-between gap-2">
                              <span
                                className={`rounded-full px-2 py-0.5 text-[10.5px] font-bold ${
                                  idx === 0
                                    ? 'bg-teal-700 text-white'
                                    : 'bg-slate-100 text-slate-600'
                                }`}
                              >
                                #{idx + 1} {idx === 0 ? 'Best Match' : 'Match'}
                              </span>
                              <span className="text-[11px] font-semibold text-slate-500">
                                {rec.state}
                              </span>
                            </div>
                            <div className="text-sm font-semibold leading-snug text-slate-900 line-clamp-2">
                              {rec.scheme_name}
                            </div>
                            <div className="mt-1.5 flex items-center justify-between text-[11px] text-slate-500">
                              <span className="truncate">{rec.hindi_source}</span>
                              <ArrowRight className="h-3.5 w-3.5 shrink-0 text-teal-700" />
                            </div>
                          </button>
                        );
                      })}
                    </div>
                  </div>
                </div>
              </div>
            )}
          </div>
        )}

        {/* TAB 2: GUIDED ELIGIBILITY FINDER */}
        {activeTab === 'eligibility' && (
          <div className="space-y-5">
            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6">
              <div className="mb-4 flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
                <div>
                  <h2 className="text-lg font-bold text-slate-900">
                    🎯 मेरे लिए सही सरकारी योजना खोजें (Guided Eligibility Finder)
                  </h2>
                  <p className="text-sm text-slate-500">
                    अपना राज्य, नागरिक वर्ग और विशेष शर्त चुनें — सहायक-HI केंद्रीय व राज्य योजनाओं की सूची तैयार करेगा।
                  </p>
                </div>
                <button
                  type="button"
                  disabled={eligibleSchemes.length === 0}
                  onClick={() => {
                    const lines = [
                      `Sarkari Saathi Eligibility Checklist | State: ${eligState} | Profile: ${eligProfile}`,
                      '='.repeat(68),
                      '',
                      ...eligibleSchemes.slice(0, 12).map(
                        (r) => `- ${r.scheme_name} (${r.state})\n  Portal: ${r.official_url || 'myscheme.gov.in'}`,
                      ),
                    ];
                    downloadTextFile('sahayak_hi_eligibility_checklist.txt', lines.join('\n'));
                  }}
                  className="inline-flex shrink-0 items-center gap-2 rounded-xl bg-teal-700 px-4 py-2.5 text-xs font-semibold text-white shadow-sm hover:bg-teal-800 disabled:opacity-40 cursor-pointer"
                >
                  <Download className="h-4 w-4" />
                  <span>डाउनलोड चेकलिस्ट (.txt)</span>
                </button>
              </div>

              <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                <div>
                  <label className="mb-1.5 block text-xs font-bold uppercase tracking-wider text-slate-500">
                    1. आपका राज्य / केंद्र शासित प्रदेश (State/UT)
                  </label>
                  <select
                    value={eligState}
                    onChange={(e) => setEligState(e.target.value)}
                    className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3.5 py-2.5 text-sm text-slate-800 focus:border-teal-600 focus:bg-white focus:outline-none"
                  >
                    {states.map((s) => (
                      <option key={s} value={s}>
                        {s === 'All' ? 'सभी राज्य और केंद्र (All States + Central)' : `${s} (+ Central Schemes)`}
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="mb-1.5 block text-xs font-bold uppercase tracking-wider text-slate-500">
                    2. विशेष पात्रता शर्तें (Special Criteria)
                  </label>
                  <div className="flex flex-wrap gap-2 pt-0.5">
                    {(
                      [
                        ['BPL / कम आय परिवार', bplOnly, setBplOnly],
                        ['दिव्यांगजन (≥40% PwD)', disabilityOnly, setDisabilityOnly],
                        ['केवल महिला योजनाएं', womenOnly, setWomenOnly],
                      ] as const
                    ).map(([label, checked, setter]) => (
                      <button
                        key={label}
                        type="button"
                        onClick={() => setter(!checked)}
                        className={`rounded-full border px-3.5 py-2 text-xs font-semibold transition cursor-pointer ${
                          checked
                            ? 'border-teal-700 bg-teal-700 text-white'
                            : 'border-slate-300 bg-slate-50 text-slate-700 hover:border-teal-500'
                        }`}
                      >
                        {checked ? '✓ ' : ''}
                        {label}
                      </button>
                    ))}
                  </div>
                </div>
              </div>

              <div className="mt-4">
                <label className="mb-2 block text-xs font-bold uppercase tracking-wider text-slate-500">
                  3. नागरिक समूह चुनें (Citizen Group)
                </label>
                <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
                  {PROFILE_OPTIONS.map((opt) => {
                    const active = eligProfile === opt.label;
                    return (
                      <button
                        key={opt.label}
                        type="button"
                        onClick={() => setEligProfile(opt.label)}
                        className={`rounded-xl border px-3 py-2.5 text-left text-xs font-semibold transition cursor-pointer ${
                          active
                            ? 'border-teal-700 bg-teal-50 text-teal-900 ring-1 ring-teal-700'
                            : 'border-slate-200 bg-slate-50 text-slate-700 hover:border-teal-300'
                        }`}
                      >
                        <div className="font-bold">{opt.short}</div>
                        <div className="mt-0.5 truncate text-[11px] font-normal text-slate-500">
                          {opt.label.split('(')[0].trim()}
                        </div>
                      </button>
                    );
                  })}
                </div>
              </div>
            </div>

            <div className="flex items-center justify-between">
              <div className="inline-flex items-center gap-2 rounded-full border border-emerald-200 bg-emerald-50 px-3.5 py-1 text-xs font-bold text-emerald-900">
                <CheckCircle2 className="h-4 w-4 text-emerald-700" />
                <span>{eligibleSchemes.length} संभावित पात्र योजनाएं मिलीं (Showing top 12)</span>
              </div>
            </div>

            <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
              {eligibleSchemes.slice(0, 12).map((rec) => (
                <div
                  key={rec.slug}
                  className="flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-5 shadow-sm transition hover:border-teal-300"
                >
                  <div>
                    <div className="mb-2 flex flex-wrap gap-1.5">
                      <span className="rounded-full bg-emerald-50 px-2.5 py-0.5 text-[11px] font-semibold text-emerald-800">
                        {rec.state}
                      </span>
                      <span className="rounded-full bg-blue-50 px-2.5 py-0.5 text-[11px] font-semibold text-blue-800">
                        {rec.category.split(',')[0].trim()}
                      </span>
                      <span className="rounded-full bg-amber-50 px-2.5 py-0.5 text-[11px] font-semibold text-amber-800">
                        {rec.hindi_source}
                      </span>
                    </div>
                    <h3 className="text-base font-bold text-slate-900">{rec.scheme_name}</h3>
                    <p className="mt-2 line-clamp-3 text-sm leading-relaxed text-slate-600">
                      {rec.hi_completion_before || rec.en_completion}
                    </p>
                  </div>

                  <div className="mt-4 flex items-center justify-between border-t border-slate-100 pt-3">
                    <button
                      type="button"
                      onClick={() => setModalScheme(rec)}
                      className="inline-flex items-center gap-1.5 text-xs font-bold text-teal-700 hover:text-teal-900 cursor-pointer"
                    >
                      <FileText className="h-3.5 w-3.5" />
                      <span>पूरी हिंदी गाइड पढ़ें</span>
                    </button>
                    {rec.official_url && (
                      <a
                        href={rec.official_url}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1 text-xs font-semibold text-slate-600 hover:text-slate-900"
                      >
                        <span>Portal</span>
                        <ExternalLink className="h-3 w-3" />
                      </a>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* TAB 3: BEFORE VS AFTER EVALUATION */}
        {activeTab === 'evaluation' && (
          <div className="space-y-6">
            {/* Top 4 KPI Bento Cards */}
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
                <div className="text-xs font-bold uppercase tracking-wider text-slate-500">
                  Adaption Track A (50 HI)
                </div>
                <div className="mt-2 flex items-baseline gap-2">
                  <span className="text-3xl font-extrabold text-teal-700">
                    {EVAL_DATA.track_a.adaption_platform_report.score_after}
                  </span>
                  <span className="text-sm font-semibold text-slate-400">
                    / 10 (was {EVAL_DATA.track_a.adaption_platform_report.score_before})
                  </span>
                </div>
                <div className="mt-1 text-xs font-bold text-emerald-700">
                  +{EVAL_DATA.track_a.adaption_platform_report.improvement_percent}% (Grade C → B)
                </div>
              </div>

              <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
                <div className="text-xs font-bold uppercase tracking-wider text-slate-500">
                  Adaption Track B (150→300)
                </div>
                <div className="mt-2 flex items-baseline gap-2">
                  <span className="text-3xl font-extrabold text-teal-700">
                    {EVAL_DATA.track_b.adaption_platform_report.score_after}
                  </span>
                  <span className="text-sm font-semibold text-slate-400">
                    / 10 (was {EVAL_DATA.track_b.adaption_platform_report.score_before})
                  </span>
                </div>
                <div className="mt-1 text-xs font-bold text-emerald-700">
                  +{EVAL_DATA.track_b.adaption_platform_report.improvement_percent}% (Grade D → B)
                </div>
              </div>

              <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
                <div className="text-xs font-bold uppercase tracking-wider text-slate-500">
                  Citizen Completeness
                </div>
                <div className="mt-2 flex items-baseline gap-2">
                  <span className="text-3xl font-extrabold text-sky-700">
                    {EVAL_DATA.track_a.after.overall_completeness_pct}%
                  </span>
                  <span className="text-sm font-semibold text-slate-400">
                    (was {EVAL_DATA.track_a.before.overall_completeness_pct}%)
                  </span>
                </div>
                <div className="mt-1 text-xs font-bold text-sky-700">
                  Numeric Fidelity: {EVAL_DATA.track_a.after.grounding_number_retention_pct}% · 0 leaks
                </div>
              </div>

              <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
                <div className="text-xs font-bold uppercase tracking-wider text-slate-500">
                  15-Query Held-Out Eval
                </div>
                <div className="mt-2 flex items-baseline gap-2">
                  <span className="text-3xl font-extrabold text-amber-600">
                    {EVAL_DATA.downstream.retrieval_recall_at_1_pct}%
                  </span>
                  <span className="text-sm font-semibold text-slate-400">Recall@1</span>
                </div>
                <div className="mt-1 text-xs font-bold text-amber-700">
                  Completeness {EVAL_DATA.downstream.before_avg_completeness_pct}% →{' '}
                  {EVAL_DATA.downstream.after_avg_completeness_pct}%
                </div>
              </div>
            </div>

            {/* Section Coverage Progress Bars */}
            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6">
              <h3 className="mb-4 text-base font-bold text-slate-900">
                Citizen-Actionable Section Coverage (Before vs. After Adaption v2)
              </h3>
              <div className="space-y-3.5">
                {Object.keys(EVAL_DATA.track_a.before.section_coverage_pct).map((key) => {
                  const bVal = EVAL_DATA.track_a.before.section_coverage_pct[key];
                  const aVal = EVAL_DATA.track_a.after.section_coverage_pct[key];
                  return (
                    <div key={key} className="grid grid-cols-1 items-center gap-2 sm:grid-cols-12">
                      <div className="text-xs font-bold uppercase tracking-wider text-slate-600 sm:col-span-2">
                        {key.replace('_', ' ')}
                      </div>
                      <div className="space-y-1 sm:col-span-8">
                        <div className="h-2.5 w-full overflow-hidden rounded-full bg-slate-100">
                          <div
                            className="h-full rounded-full bg-slate-400"
                            style={{ width: `${bVal}%` }}
                          />
                        </div>
                        <div className="h-2.5 w-full overflow-hidden rounded-full bg-emerald-50">
                          <div
                            className="h-full rounded-full bg-teal-600"
                            style={{ width: `${aVal}%` }}
                          />
                        </div>
                      </div>
                      <div className="text-right text-xs font-bold text-slate-800 sm:col-span-2">
                        <span className="text-slate-400">{bVal}%</span> →{' '}
                        <span className="text-teal-700">{aVal}%</span>
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>

            {/* Dual PNG Charts */}
            <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
              <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
                <img
                  src="/figures/adaption_and_completeness_comparison.png"
                  alt="Adaption Platform & Downstream Benchmark Comparison"
                  className="w-full rounded-xl"
                />
              </div>
              <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
                <img
                  src="/figures/section_coverage_breakdown.png"
                  alt="Citizen-Actionable Section Coverage"
                  className="w-full rounded-xl"
                />
              </div>
            </div>

            {/* Interactive 50-Row Before vs After Inspector */}
            {inspectedItem && (
              <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6">
                <div className="mb-4 flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
                  <div>
                    <h3 className="text-base font-bold text-slate-900">
                      Side-by-Side Row Inspector (50 Curated Hindi Schemes)
                    </h3>
                    <p className="text-xs text-slate-500">
                      Row {inspectIndex + 1} of {curatedHindi.length}: {inspectedItem.scheme_name} (
                      {inspectedItem.state})
                    </p>
                  </div>
                  <div className="flex items-center gap-3">
                    <input
                      type="range"
                      min={0}
                      max={curatedHindi.length - 1}
                      value={inspectIndex}
                      onChange={(e) => setInspectIndex(Number(e.target.value))}
                      className="w-44 accent-teal-700"
                    />
                    <span className="rounded-lg bg-slate-100 px-2.5 py-1 text-xs font-bold text-slate-700">
                      #{inspectIndex + 1}
                    </span>
                  </div>
                </div>

                <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                  <div className="rounded-xl border border-rose-200 bg-rose-50/70 p-4">
                    <div className="mb-2 text-xs font-bold uppercase tracking-wider text-rose-800">
                      Before · Seed Hindi CSV
                    </div>
                    <p className="mb-2 text-xs font-semibold text-rose-900">
                      Prompt: {inspectedItem.hi_prompt_before}
                    </p>
                    <p className="text-sm leading-relaxed text-rose-950">
                      {inspectedItem.hi_completion_before}
                    </p>
                  </div>
                  <div className="rounded-xl border border-emerald-200 bg-emerald-50/70 p-4">
                    <div className="mb-2 text-xs font-bold uppercase tracking-wider text-emerald-800">
                      After · Adaption Post-Audit v2
                    </div>
                    <div className="max-h-80 overflow-y-auto pr-1 text-sm">
                      <HindiMarkdown content={inspectedItem.hi_completion_after} />
                    </div>
                  </div>
                </div>
              </div>
            )}
          </div>
        )}

        {/* TAB 4: METHODOLOGY & TEAM */}
        {activeTab === 'methodology' && (
          <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
            <div className="space-y-5 lg:col-span-8">
              <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
                <h2 className="mb-4 text-lg font-bold text-slate-900">
                  Pipeline Architecture &amp; Adaption Methodology
                </h2>
                <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                  <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
                    <div className="mb-1 text-xs font-bold uppercase text-teal-700">
                      1. Licensed Seed Data
                    </div>
                    <p className="text-sm leading-relaxed text-slate-700">
                      Curated 150 Central &amp; Hindi-belt schemes from{' '}
                      <code className="rounded bg-slate-200 px-1 text-xs">
                        smartduketech/indian-government-schemes-2025
                      </code>{' '}
                      (<strong>CC-BY-4.0</strong>), cleaning HTML artifacts and building a 50-row Hindi
                      baseline + 150-row English baseline.
                    </p>
                  </div>
                  <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
                    <div className="mb-1 text-xs font-bold uppercase text-teal-700">
                      2. Dual-Track Adaption
                    </div>
                    <p className="text-sm leading-relaxed text-slate-700">
                      <strong>Track A</strong> (50 HI, ID{' '}
                      <code className="text-xs">72176299...</code>): <strong>6.0 → 7.9 (+31.7%)</strong>.{' '}
                      <strong>Track B</strong> (150→300 IN/hi, ID{' '}
                      <code className="text-xs">27ad8900...</code>): <strong>4.0 → 8.5 (+112.5%)</strong>.
                    </p>
                  </div>
                  <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
                    <div className="mb-1 text-xs font-bold uppercase text-teal-700">
                      3. Post-Audit v2 &amp; Zero Leaks
                    </div>
                    <p className="text-sm leading-relaxed text-slate-700">
                      Repaired stray multilingual subtokens across Track A &amp; B down to{' '}
                      <strong>0 leaks</strong>, added 5 source-grounding correction banners (
                      <strong>92.1%</strong> numeric retention), and scored <strong>4.9/5</strong> on a
                      10-row stratified audit.
                    </p>
                  </div>
                  <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
                    <div className="mb-1 text-xs font-bold uppercase text-teal-700">
                      4. Hybrid TF-IDF + TypeScript UI
                    </div>
                    <p className="text-sm leading-relaxed text-slate-700">
                      Combines <code className="text-xs">char_wb</code> TF-IDF + Hindi/Hinglish/Lakh
                      normalization achieving <strong>100.0% Recall@1</strong> across 15 unseen citizen
                      queries.
                    </p>
                  </div>
                </div>
              </div>

              <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
                <h3 className="mb-3 flex items-center gap-2 text-base font-bold text-slate-900">
                  <ShieldCheck className="h-5 w-5 text-teal-700" />
                  <span>Limitations &amp; Responsible Disclaimers</span>
                </h3>
                <ul className="list-disc space-y-2 pl-5 text-sm text-slate-700">
                  <li>
                    Scheme rules reflect the July 2026 CC-BY-4.0 snapshot; always confirm final amounts
                    on official <code className="text-xs">myscheme.gov.in</code> portals before applying.
                  </li>
                  <li>
                    Responses use standard Devanagari Hindi (खड़ी बोली) rather than regional rural
                    dialects.
                  </li>
                  <li>
                    Zero personal, private, or confidential data is included anywhere in the dataset.
                  </li>
                </ul>
              </div>
            </div>

            <div className="space-y-5 lg:col-span-4">
              <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
                <div className="mb-3 flex items-center gap-2 text-base font-bold text-slate-900">
                  <Users className="h-5 w-5 text-teal-700" />
                  <span>Team Striver</span>
                </div>
                <div className="space-y-3">
                  <div className="rounded-xl border border-slate-200 bg-slate-50 p-3.5">
                    <div className="font-bold text-slate-900">Tarun Kushwaha</div>
                    <div className="text-xs text-slate-500">Team Lead · Dataset, Eval &amp; UI</div>
                  </div>
                  <div className="rounded-xl border border-slate-200 bg-slate-50 p-3.5">
                    <div className="font-bold text-slate-900">Kritika Jha</div>
                    <div className="text-xs text-slate-500">Co-Builder · Hindi Audit &amp; Curation</div>
                  </div>
                </div>
              </div>

              <div className="rounded-2xl border border-teal-200 bg-teal-50 p-5">
                <div className="mb-1 flex items-center gap-2 text-sm font-bold text-teal-900">
                  <Award className="h-4 w-4" />
                  <span>Adaption Dataset Challenge 2026</span>
                </div>
                <p className="text-xs leading-relaxed text-teal-800">
                  Organised by Hackyard in collaboration with Adaption. All datasets, evaluation scripts,
                  and audit worksheets are open-source in the public repository.
                </p>
              </div>
            </div>
          </div>
        )}
      </main>

      {/* Full Guide Modal for Eligibility Finder */}
      {modalScheme && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 p-4 backdrop-blur-xs">
          <div className="max-h-[88vh] w-full max-w-3xl overflow-y-auto rounded-2xl bg-white p-6 shadow-2xl">
            <div className="mb-4 flex items-start justify-between gap-4 border-b border-slate-100 pb-4">
              <div>
                <div className="mb-1 flex gap-2 text-xs font-semibold">
                  <span className="rounded-full bg-emerald-50 px-2.5 py-0.5 text-emerald-800">
                    {modalScheme.state}
                  </span>
                  <span className="rounded-full bg-amber-50 px-2.5 py-0.5 text-amber-800">
                    {modalScheme.hindi_source}
                  </span>
                </div>
                <h3 className="text-lg font-bold text-slate-900">{modalScheme.scheme_name}</h3>
              </div>
              <button
                type="button"
                onClick={() => setModalScheme(null)}
                className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-700 cursor-pointer"
                aria-label="Close modal"
              >
                <X className="h-5 w-5" />
              </button>
            </div>
            <HindiMarkdown
              content={
                modalScheme.hi_completion_after ||
                modalScheme.hi_completion_before ||
                modalScheme.en_completion
              }
            />
            <div className="mt-5 flex justify-end gap-2 border-t border-slate-100 pt-4">
              {modalScheme.official_url && (
                <a
                  href={modalScheme.official_url}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1.5 rounded-lg bg-teal-700 px-4 py-2 text-xs font-semibold text-white hover:bg-teal-800"
                >
                  <span>Official Portal</span>
                  <ExternalLink className="h-3.5 w-3.5" />
                </a>
              )}
              <button
                type="button"
                onClick={() => setModalScheme(null)}
                className="rounded-lg border border-slate-200 px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50 cursor-pointer"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
