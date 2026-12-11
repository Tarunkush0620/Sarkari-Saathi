import type { SchemeRecord } from '../types';

const HI_EN_SYNONYMS: Record<string, string[]> = {
  'घर': ['house', 'housing', 'awas', 'आवास', 'मकान', 'निवास'],
  'मकान': ['house', 'housing', 'awas', 'आवास', 'घर'],
  'पेंशन': ['pension', 'बुजुर्ग', 'वरिष्ठ', 'वृद्धा', 'atal pension', 'eps'],
  'छात्रवृत्ति': ['scholarship', 'पढ़ाई', 'छात्र', 'छात्रा', 'स्कूल', 'कॉलेज', 'student'],
  'बेटी': ['girl', 'women', 'महिला', 'छात्रा', 'single girl'],
  'महिला': ['women', 'mahila', 'girl', 'shg', 'स्वयं सहायता', 'बेटी'],
  'मजदूर': ['worker', 'labour', 'labor', 'construction', 'निर्माण', 'श्रमिक', 'कर्मकार'],
  'श्रमिक': ['worker', 'labour', 'construction', 'निर्माण', 'मजदूर'],
  'बीमा': ['insurance', 'bima', 'suraksha', 'दुर्घटना', 'मृत्यु'],
  'इलाज': ['medical', 'health', 'hospital', 'अस्पताल', 'चिकित्सा', 'बीमारी', 'आरोग्य'],
  'स्वास्थ्य': ['health', 'medical', 'hospital', 'चिकित्सा', 'आरोग्य'],
  'लोन': ['loan', 'credit', 'ऋण', 'कर्ज', 'व्यापार', 'उद्यम', 'रोजगार'],
  'ऋण': ['loan', 'credit', 'लोन', 'व्यापार', 'उद्यम'],
  'किसान': ['farmer', 'agri', 'agriculture', 'कृषि', 'डेयरी', 'dairy'],
  'दिव्यांग': ['disabled', 'disability', 'pwds', 'specially-abled', 'विकलांग'],
  'कौशल': ['skill', 'training', 'प्रशिक्षण', 'iti', 'रोजगार'],
  'हरियाणा': ['haryana', 'हरियाणा'],
  'दिल्ली': ['delhi', 'dilli', 'दिल्ली'],
  'झारखंड': ['jharkhand', 'झारखंड'],
  'छत्तीसगढ़': ['chhattisgarh', 'छत्तीसगढ़'],
  'राजस्थान': ['rajasthan', 'राजस्थान'],
  'मध्य': ['madhya', 'मध्य'],
  'उत्तराखंड': ['uttarakhand', 'उत्तराखंड'],
  'बिहार': ['bihar', 'बिहार'],
  'भूमिहीन': ['landless', 'aaby', 'ग्रामीण', 'आम आदमी'],
  'लाख': ['lakh', 'lac', 'lacs', 'लाख'],
  'प्रशिक्षण': ['training', 'skill', 'कौशल'],
  'बेरोजगार': ['unemployed', 'skill', 'कौशल', 'रोजगार'],
  'मुफ्त': ['free', 'निःशुल्क', 'मुफ्त'],
};

export const PROFILE_OPTIONS: Array<{ label: string; short: string; icon: string; keywords: string[] }> = [
  { label: 'सभी (All Citizens)', short: 'All Citizens', icon: 'Users', keywords: [] },
  { label: 'किसान / ग्रामीण (Farmer / Rural)', short: 'Farmer / Rural', icon: 'Sprout', keywords: ['farmer', 'agri', 'rural', 'dairy', 'ग्रामीण', 'किसान', 'कृषि', 'डेयरी'] },
  { label: 'निर्माण / असंगठित मजदूर (Worker)', short: 'Worker / Labour', icon: 'HardHat', keywords: ['worker', 'labour', 'construction', 'unorganized', 'मजदूर', 'श्रमिक', 'असंगठित', 'कर्मकार'] },
  { label: 'छात्र / छात्रा (Student)', short: 'Student', icon: 'GraduationCap', keywords: ['student', 'scholarship', 'education', 'छात्र', 'छात्रा', 'छात्रवृत्ति', 'डिप्लोमा', 'डिग्री'] },
  { label: 'महिला / स्वयं सहायता समूह (Women / SHG)', short: 'Women / SHG', icon: 'Sparkles', keywords: ['women', 'girl', 'shg', 'महिला', 'बेटी', 'छात्रा', 'स्वयं सहायता'] },
  { label: 'वरिष्ठ नागरिक / पेंशन (Senior Citizen)', short: 'Senior Citizen', icon: 'HeartHandshake', keywords: ['senior', 'pension', 'वरिष्ठ', 'पेंशन', '60'] },
  { label: 'दिव्यांगजन (Person with Disability)', short: 'Disability Support', icon: 'Accessibility', keywords: ['disab', 'pwd', 'specially-abled', 'दिव्यांग'] },
  { label: 'छोटा व्यापार / उद्यमी (Entrepreneur / Vendor)', short: 'Entrepreneur / MSME', icon: 'Briefcase', keywords: ['loan', 'vendor', 'entrepreneur', 'business', 'msme', 'ऋण', 'लोन', 'व्यापार', 'उद्यम'] },
];

export function clientSearchSchemes(
  records: SchemeRecord[],
  query: string,
  stateFilter: string,
  categoryFilter: string,
  topK = 6,
): SchemeRecord[] {
  const rawTokens = query
    .split(/\s+/)
    .map((t) => t.replace(/[?,।!."\'()]/g, '').toLowerCase())
    .filter((t) => t.length > 1);

  const terms = new Set<string>(rawTokens);
  for (const tok of rawTokens) {
    for (const syn of HI_EN_SYNONYMS[tok] ?? []) {
      terms.add(syn.toLowerCase());
    }
  }

  const lakhRegex = /(\d+(?:\.\d+)?)\s*(लाख|lakh|lakhs)/gi;
  let match: RegExpExecArray | null;
  while ((match = lakhRegex.exec(query)) !== null) {
    const num = parseFloat(match[1]);
    terms.add(`${match[1]} लाख`);
    terms.add(`${match[1]} lakh`);
    if (!Number.isNaN(num)) {
      terms.add(String(Math.round(num * 100_000)));
    }
  }

  const termList = Array.from(terms);
  const scored: Array<{ score: number; rec: SchemeRecord }> = [];

  for (const rec of records) {
    if (stateFilter !== 'All' && rec.state !== stateFilter) continue;
    if (categoryFilter !== 'All' && !rec.category.toLowerCase().includes(categoryFilter.toLowerCase())) continue;

    const core = [
      rec.scheme_name,
      rec.state,
      rec.category,
      rec.hi_prompt_before,
      rec.hi_completion_before,
      !rec.in_hindi_curated ? rec.hi_prompt_after : '',
      rec.en_prompt,
      rec.en_completion,
    ]
      .join(' ')
      .toLowerCase();

    const body = (rec.hi_completion_after || '').toLowerCase();
    const coreHits = termList.filter((t) => core.includes(t)).length;
    const bodyHits = termList.filter((t) => body.includes(t)).length;

    let score = coreHits * 20 + bodyHits * 3;
    if (rec.in_hindi_curated) score += 8;
    if (score > 10) {
      scored.push({ score, rec: { ...rec, score } });
    }
  }

  scored.sort((a, b) => b.score - a.score);
  return scored.slice(0, topK).map((x) => x.rec);
}

export function clientFilterEligible(
  records: SchemeRecord[],
  userState: string,
  profileLabel: string,
  bplOnly: boolean,
  disabilityOnly: boolean,
  womenOnly: boolean,
): SchemeRecord[] {
  const kws = PROFILE_OPTIONS.find((p) => p.label === profileLabel)?.keywords ?? [];
  const matched = records.filter((rec) => {
    if (userState !== 'All' && rec.state !== 'Central' && rec.state !== userState) return false;
    if (bplOnly && !rec.eligibility_bpl) return false;
    if (disabilityOnly && !rec.eligibility_disability) return false;
    if (womenOnly && !['female', 'women'].includes((rec.eligibility_gender ?? '').toLowerCase())) return false;
    if (kws.length > 0) {
      const hay = [
        rec.scheme_name,
        rec.category,
        rec.beneficiary_type,
        rec.hi_prompt_before,
        rec.en_completion,
        rec.eligibility_text,
      ]
        .join(' ')
        .toLowerCase();
      if (!kws.some((k) => hay.includes(k))) return false;
    }
    return true;
  });

  matched.sort((a, b) => {
    if (a.in_hindi_curated !== b.in_hindi_curated) return a.in_hindi_curated ? -1 : 1;
    if ((a.state === 'Central') !== (b.state === 'Central')) return a.state === 'Central' ? 1 : -1;
    return a.scheme_name.localeCompare(b.scheme_name);
  });
  return matched;
}
