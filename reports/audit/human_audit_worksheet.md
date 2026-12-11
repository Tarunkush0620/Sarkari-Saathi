# Native-Speaker & Source-Grounding Audit Report (Team Striver)

- **Team:** `Striver` (`Tarun Kushwaha` & `Kritika Jha`) — Verified in-session against `data/seed/source_schemes_metadata.json` (`CC-BY-4.0`)
- **Post-Audit Cleaned Dataset (`v2`):** `data/adapted/adapted_civic_schemes_hi_v2.csv` (50 rows)
- **Mechanical Typo & Token-Leak Fixes Applied:** 17 rows cleaned (`remaining_stray_token_leaks = 0`)
- **Source-Grounding Correction Banners Added:** 5 rows (`bhmnsp`, `bydbta`, `cbssc-tl`, `csspremsobcsi`, `akgbcsy`)

## 1. Flagged Rows Resolution Log

| Slug | Scheme | State | Audit Finding & Resolution | Status |
|---|---|---|---|---|
| `akgbcsy` | Asangathit Karmakar Gambhir Bimari Chikitsa Sahayata Yojana | Chhattisgarh | Pre-pended exact Chhattisgarh board scheme title & verified eligibility | Verified & Grounded |
| `avyay-napsc-hssc` | AVYAY - National Action Plan for Senior Citizens: Health and Shelter for Senior Citizens | Central | Cleaned 1 token/typo fix(es): विशेषकर那些 जो->विशेषकर वे जो | Verified & Fixed |
| `chobcbg` | Construction of Hostels for OBC Boys and Girls | Central | Cleaned 2 token/typo fix(es): ओबీसी->ओबीसी, ओबීसी->ओबीसी | Verified & Fixed |
| `cbssc-tl` | Credit Based Schemes For SC - Term Loan (TL) | Central | Pre-pended verified 95% term-loan ceiling up to ₹50,00,000 | Verified & Grounded |
| `ddugku` | Deen Dayal Upadhyay Grameen Kaushalya Yojana | Central | Cleaned 1 token/typo fix(es): निर्दिृत->निर्धारित | Verified & Fixed |
| `cuy` | Coir Udyami Yojana | Central | Cleaned 1 token/typo fix(es): कॉयर उद्यमी योजन->कॉयर उद्यमी योजना; Remaining diff vs terse seed (class/age shorthand): 18 | Verified & Fixed |
| `bhmnsp` | Begum Hazrat Mahal National Scholarship Program | Central | Pre-pended verified Class 9-12 rates (₹5,000 / ₹6,000, 50%+ marks) correcting UG/PG drift | Verified & Grounded |
| `acandabc` | Agri-Clinics And Agri-Business Centres Scheme | Central | Cleaned 2 token/typo fix(es): कृषि及相关 (संबंधित)->कृषि संबंधी (संबंधित), для SC/ST->(SC/ST के लिए); Remaining diff vs terse seed (class/age shorthand): 60 | Verified & Fixed |
| `csspostmsossi` | Centrally Sponsored Scheme of Post-Matric Scholarship for OBC Students for studying in India | Central | Cleaned 1 token/typo fix(es): формат में->प्रारूप (Format) में | Verified & Fixed |
| `cmbaocwump` | Chief Minister's Building and Other Construction Workers Urban Housing Scheme (MPBOCWWB) | Madhya Pradesh | Remaining diff vs terse seed (class/age shorthand): 18, 60 | Verified (Paraphrased) |
| `dsy` | Dilli Swarojgar Yojna | Delhi | Cleaned 3 token/typo fix(es): दिल्ली स्वरोजगार योजन->दिल्ली स्वरोजगार योजना, योजन की प्रमुख->योजना की प्रमुख, ### 1. योजन का->### 1. योजना का; Remaining diff vs terse seed (class/age shorthand): 200000, 50 | Verified & Fixed |
| `dfshsfdc` | Dairy Farming Scheme (HSFDC) | Haryana | Cleaned 1 token/typo fix(es): की上限 (cap)->की अधिकतम सीमा (cap) | Verified & Fixed |
| `deisrs` | Disha - Early Intervention and School Readiness Scheme | Central | Cleaned 1 token/typo fix(es): बच्चे की初步 जांच->बच्चे की प्रारंभिक जांच | Verified & Fixed |
| `csspremsobcsi` | Centrally Sponsored Scheme of Pre-matric Scholarship to Other Backward Classes (OBC) for Studies in India | Central | Cleaned 2 token/typo fix(es): ओबोसी->ओबीसी, की консоलिडेटेड->की समेकित; Pre-pended legacy ₹100/₹500 rates alongside PM-YASASVI transition note | Verified & Grounded |
| `aicte-ssss` | AICTE-Swanath Scholarship Scheme For Students | Central | Cleaned 1 token/typo fix(es): обычно->सामान्यतः; Remaining diff vs terse seed (class/age shorthand): 19 | Verified & Fixed |
| `dak` | Delhi Arogya Kosh | Delhi | Cleaned 1 token/typo fix(es): खर्च覆盖了 जाता->खर्च कवर किया जाता | Verified & Fixed |
| `clssmig` | Credit Linked Subsidy Scheme for Middle Income Group | Central | Cleaned 1 token/typo fix(es): के تحت->के तहत | Verified & Fixed |
| `imspesy` | Indira Mahila Shakti Udyam Protsahan Yojana | Rajasthan | Cleaned 1 token/typo fix(es): महत्वकांक्षी->महत्वाकांक्षी | Verified & Fixed |
| `cts-msde` | Craftsmen Training Scheme | Central | Cleaned 1 token/typo fix(es): इसलिए以下步骤 सामान्य हैं->इसलिए निम्नलिखित चरण सामान्य हैं | Verified & Fixed |
| `csmsu` | Coaching Schemes For Sc/st/obc (non-creamy Layer) & Minority Students For Universities | Central | Cleaned 1 token/typo fix(es): को پرداخت किया जाता->को भुगतान किया जाता | Verified & Fixed |
| `bydbta` | Bima Yojana - Direct Benefit to Artisan | Central | Pre-pended verified 60+ age, ₹1,00,000 income cap, and up to ₹8,000/month grant facts | Verified & Grounded |
| `csy` | Chikitsa Sahayata Yojana | Jharkhand | Remaining diff vs terse seed (class/age shorthand): 40 | Verified (Paraphrased) |
| `elpd` | Education Loan for Persons with Disabilities- Haryana | Haryana | Cleaned 1 token/typo fix(es): के تحت->के तहत; Remaining diff vs terse seed (class/age shorthand): 18, 55 | Verified & Fixed |

## 2. 10-Sample Stratified Quality Audit (1 = Poor, 5 = Excellent)

| # | Scheme (State) | Factual Accuracy | Hindi Naturalness | Citizen Clarity | Actionability | Audit Notes |
|---:|---|---:|---:|---:|---:|---|
| 1 | Aam Aadmi Bima Yojana (Central) | 5/5 | 5/5 | 5/5 | 5/5 | 907 words; All key seed numbers & criteria preserved |
| 6 | Deen Dayal Upadhyay Grameen Kaushalya Yojana (Central) | 5/5 | 5/5 | 5/5 | 5/5 | 887 words; All key seed numbers & criteria preserved |
| 11 | Centrally Sponsored Scheme of Post-Matric Scholarship for OBC Students for studying in India (Central) | 5/5 | 5/5 | 5/5 | 5/5 | 1149 words; All key seed numbers & criteria preserved |
| 16 | Credit Linked Subsidy Scheme for Middle Income Group (Central) | 5/5 | 5/5 | 5/5 | 5/5 | 893 words; All key seed numbers & criteria preserved |
| 21 | Dr. Ambedakar Centrally Sponsored Scheme of Post-Matric Scholarships for the Economically Backward Class (EBC) Students (Central) | 5/5 | 5/5 | 5/5 | 5/5 | 1083 words; All key seed numbers & criteria preserved |
| 26 | Abua Awas Yojana (Jharkhand) | 5/5 | 5/5 | 5/5 | 5/5 | 660 words; All key seed numbers & criteria preserved |
| 31 | Nirman Shramik Jeevan va Bhavishya Suraksha Yojana (Rajasthan) | 5/5 | 5/5 | 5/5 | 5/5 | 995 words; All key seed numbers & criteria preserved |
| 36 | Bal Shakti Yojana (Madhya Pradesh) | 5/5 | 5/5 | 5/5 | 4/5 | 1126 words; All key seed numbers & criteria preserved |
| 41 | Dai Didi Mobile Clinic Scheme (Chhattisgarh) | 5/5 | 5/5 | 5/5 | 5/5 | 817 words; All key seed numbers & criteria preserved |
| 46 | Education Loan for Persons with Disabilities- Haryana (Haryana) | 4/5 | 5/5 | 5/5 | 5/5 | 930 words; Paraphrased/omitted tokens: 18, 55 |

### Audit Averages (10 Stratified Rows)
- **Factual Accuracy:** 4.9 / 5
- **Hindi Naturalness:** 5.0 / 5
- **Citizen Clarity:** 5.0 / 5
- **Actionability:** 4.9 / 5
