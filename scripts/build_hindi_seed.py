"""Generate the grounded 50-row Hindi civic & welfare schemes seed dataset.

Every row maps 1-to-1 to a verified CC-BY-4.0 scheme record in
`data/source_schemes_metadata.json` (sourced from
`smartduketech/indian-government-schemes-2025`).

The baseline (`seed_civic_schemes_hi.csv`) intentionally reflects realistic
terse citizen-portal Q&A before Adaption Adaptive Data optimization: short
user queries and compact 1-2 sentence answers without step-by-step checklists,
document lists, or guided structure.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

# Each tuple: (slug, hi_prompt, hi_completion_baseline, en_prompt, en_completion_baseline)
CURATED_50: list[tuple[str, str, str, str, str]] = [
    (
        "aaby",
        "आम आदमी बीमा योजना (AABY) क्या है और इसमें कितना बीमा मिलता है?",
        "आम आदमी बीमा योजना ग्रामीण भूमिहीन और बीपीएल परिवारों के लिए जीवन एवं दुर्घटना बीमा योजना है। इसमें प्राकृतिक मृत्यु पर ₹30,000 और दुर्घटना मृत्यु या पूर्ण स्थायी विकलांगता पर ₹75,000 मिलते हैं।",
        "What is Aam Aadmi Bima Yojana (AABY) and how much insurance cover does it provide?",
        "AABY is a life and accident insurance scheme for rural landless and BPL households aged 18-59. It provides ₹30,000 on natural death and ₹75,000 on accidental death or total permanent disability.",
    ),
    (
        "apy",
        "अटल पेंशन योजना में कौन जुड़ सकता है और कितनी पेंशन मिलती है?",
        "अटल पेंशन योजना 18 से 40 वर्ष के असंगठित क्षेत्र के बचत खाताधारकों (गैर-आयकरदाता) के लिए है। 60 वर्ष की आयु के बाद ₹1,000 से ₹5,000 प्रति माह तक की न्यूनतम गारंटी पेंशन मिलती है।",
        "Who can join Atal Pension Yojana and how much pension is guaranteed?",
        "Atal Pension Yojana is for savings account holders aged 18-40 who are not income-tax payers. Subscribers receive a guaranteed minimum pension of ₹1,000 to ₹5,000 per month from age 60.",
    ),
    (
        "abvky",
        "अटल बीमित व्यक्ति कल्याण योजना में बेरोजगारी भत्ता कैसे मिलता है?",
        "ESIC के वे बीमित कर्मचारी जो कम से कम 2 वर्ष की सेवा के बाद बेरोजगार हो गए हों, वे esic.gov.in पर आवेदन कर सकते हैं। इसमें अधिकतम 90 दिनों तक औसत दैनिक कमाई का 50% राहत भत्ता मिलता है।",
        "How do insured workers get unemployment relief under Atal Beemit Vyakti Kalyan Yojana?",
        "ESIC insured persons with at least 2 years of insurable employment who become unemployed can claim via esic.gov.in. It pays 50% of average daily earnings for up to 90 days.",
    ),
    (
        "eps",
        "कर्मचारी पेंशन योजना (EPS) के लिए कम से कम कितने साल की नौकरी जरूरी है?",
        "EPF अधिनियम के अंतर्गत आने वाले कर्मचारियों को 58 वर्ष की आयु में पेंशन पाने के लिए कम से कम 10 वर्ष की पात्र सेवा पूरी करनी होती है। 50 से 58 वर्ष के बीच प्रारंभिक पेंशन का विकल्प भी है।",
        "What is the minimum service required for Employees' Pension Scheme (EPS)?",
        "EPF members need at least 10 years of eligible service for superannuation pension at age 58, or reduced early pension between ages 50 and 58.",
    ),
    (
        "day-nrlm",
        "दीनदयाल अंत्योदय योजना (DAY-NRLM) से ग्रामीण महिलाओं के स्वयं सहायता समूह को क्या लाभ है?",
        "DAY-NRLM के तहत प्रत्येक गरीब ग्रामीण परिवार की एक महिला को स्वयं सहायता समूह (SHG) से जोड़ा जाता है और बैंक लिंकेज द्वारा ऋण व आजीविका सहायता दी जाती है। पंजीकरण aajeevika.gov.in से होता है।",
        "How does DAY-NRLM support rural women's Self Help Groups?",
        "DAY-NRLM brings one woman per rural poor household into Self Help Groups with bank-linkage and livelihood credit support; registration is available on aajeevika.gov.in.",
    ),
    (
        "ddugku",
        "ग्रामीण युवाओं के लिए दीन दयाल उपाध्याय ग्रामीण कौशल्य योजना (DDU-GKY) क्या है?",
        "यह 15 से 35 वर्ष के गरीब ग्रामीण युवाओं को मुफ्त कौशल प्रशिक्षण और रोजगार दिलाने की योजना है। विशेष श्रेणियों के लिए ऊपरी आयु सीमा अधिक है और कौशल पंजी पोर्टल पर पंजीकरण होता है।",
        "What is DDU-GKY for rural youth?",
        "DDU-GKY provides industry-relevant skill training and placement support to poor rural youth aged 15-35 via Kaushal Panjee registration.",
    ),
    (
        "msssgc",
        "इकलौती बेटी के लिए सीबीएसई मेरिट छात्रवृत्ति योजना की पात्रता और राशि क्या है?",
        "सीबीएसई 10वीं में 70% या अधिक अंक पाने वाली इकलौती बेटी को कक्षा 11वीं और 12वीं में अधिकतम 2 वर्ष तक ₹1,000 प्रति माह छात्रवृत्ति मिलती है। आवेदन सीबीएसई की आधिकारिक वेबसाइट पर होता है।",
        "What are the eligibility and amount for CBSE Merit Scholarship for Single Girl Child?",
        "Single girl children scoring 70%+ in CBSE Class 10 studying in Classes 11-12 receive ₹1,000/month for up to 2 years through the CBSE portal.",
    ),
    (
        "aicte-ssss",
        "एआईसीटीई स्वनाथ छात्रवृत्ति योजना किन छात्रों को मिलती है?",
        "यह अनाथ छात्रों, कोविड-19 से माता-पिता खोने वाले छात्रों या शहीद सशस्त्र/अर्धसैनिक बल कर्मियों के बच्चों को डिग्री/डिप्लोमा पढ़ाई के लिए ₹50,000 प्रति वर्ष देती है। पारिवारिक आय ₹8 लाख से अधिक नहीं होनी चाहिए।",
        "Which students are eligible for the AICTE-Swanath Scholarship Scheme?",
        "Orphans, students who lost parents to Covid-19, or wards of martyred armed/paramilitary personnel with family income up to ₹8,00,000/year get ₹50,000 per annum.",
    ),
    (
        "sak-dip",
        "दिव्यांग डिप्लोमा छात्रों के लिए एआईसीटीई सक्षम छात्रवृत्ति में कितनी मदद मिलती है?",
        "40% या उससे अधिक दिव्यांगता वाले और ₹8 लाख से कम पारिवारिक आय वाले डिप्लोमा छात्रों को ₹50,000 प्रति वर्ष (अधिकतम 3 वर्ष) की छात्रवृत्ति नेशनल स्कॉलरशिप पोर्टल के माध्यम से मिलती है।",
        "How much support is given under AICTE Saksham Scholarship for specially-abled diploma students?",
        "Students with 40%+ disability and family income up to ₹8,00,000/year admitted to AICTE diploma courses receive ₹50,000/year for up to 3 years via NSP.",
    ),
    (
        "sak-deg",
        "दिव्यांग डिग्री छात्रों के लिए एआईसीटीई सक्षम छात्रवृत्ति की शर्तें क्या हैं?",
        "एआईसीटीई मान्यता प्राप्त डिग्री कोर्स में प्रथम या द्वितीय वर्ष (लेटरल एंट्री) में प्रवेश लेने वाले 40%+ दिव्यांग छात्रों को ₹50,000 प्रति वर्ष (अधिकतम 4 वर्ष) मिलते हैं, बशर्ते पारिवारिक आय ₹8 लाख से अधिक न हो।",
        "What are the conditions for AICTE Saksham Scholarship for degree students?",
        "Specially-abled students (40%+ disability) in AICTE degree programs with family income up to ₹8,00,000/year get ₹50,000/year for up to 4 years.",
    ),
    (
        "csspostmsossi",
        "ओबीसी छात्रों के लिए पोस्ट-मैट्रिक छात्रवृत्ति योजना क्या है?",
        "यह केंद्र प्रायोजित योजना 10वीं के बाद मान्यता प्राप्त कॉलेज/उच्च शिक्षा में पढ़ने वाले ओबीसी छात्रों को डीबीटी के माध्यम से भरण-पोषण भत्ता देती है। आवेदन नेशनल स्कॉलरशिप पोर्टल पर किया जाता है।",
        "What is the Post-Matric Scholarship for OBC Students?",
        "It provides DBT maintenance allowance to OBC students pursuing post-matriculation studies in India through the National Scholarship Portal.",
    ),
    (
        "csspremsobcsi",
        "ओबीसी छात्रों के लिए प्री-मैट्रिक छात्रवृत्ति में कितने रुपये मिलते हैं?",
        "₹2,50,000 से कम वार्षिक पारिवारिक आय वाले ओबीसी छात्रों को डे-स्कॉलर के लिए ₹100/माह, हॉस्टलर (कक्षा 3-10) के लिए ₹500/माह (10 माह) और ₹500 वार्षिक अनुदान मिलता है।",
        "How much scholarship is given under Pre-Matric Scholarship for OBC Students?",
        "OBC students with parental income up to ₹2,50,000/year receive ₹100/month (day scholars) or ₹500/month (hostellers, Classes 3-10) for 10 months plus ₹500/year ad-hoc grant.",
    ),
    (
        "bhmnsp",
        "बेगम हजरत महल राष्ट्रीय छात्रवृत्ति किन छात्राओं के लिए है?",
        "यह छह अधिसूचित अल्पसंख्यक समुदायों की कक्षा 9 से 12 की छात्राओं के लिए है जिनके पिछले वर्ष कम से कम 50% अंक हों। कक्षा 9-10 को ₹5,000 और 11-12 को ₹6,000 मिलते हैं।",
        "Who is eligible for the Begum Hazrat Mahal National Scholarship Program?",
        "Minority girl students in Classes 9-12 with 50%+ previous marks get ₹5,000 (Classes 9-10) and ₹6,000 (Classes 11-12) via NSP.",
    ),
    (
        "avyay-napsc-hssc",
        "गरीब और बेसहारा वरिष्ठ नागरिकों के लिए AVYAY वृद्धाश्रम एवं स्वास्थ्य योजना क्या है?",
        "अव्यय योजना के तहत जरूरतमंद, बीमार या अल्जाइमर/डिमेंशिया से पीड़ित वरिष्ठ नागरिकों को वृद्धाश्रम में आश्रय, भोजन और चिकित्सा देखभाल की सुविधा दी जाती है। राज्य ई-अनुदान पोर्टल से संस्थाएं इसे चलाती हैं।",
        "What is the AVYAY scheme for indigent senior citizens?",
        "AVYAY funds shelter, food, and medical care in Senior Citizen Homes for indigent or seriously ill elderly citizens via the E-anudaan portal.",
    ),
    (
        "dddrs",
        "दीनदयाल दिव्यांग पुनर्वास योजना (DDRS) से दिव्यांग बच्चों को क्या सहायता मिलती है?",
        "DDRS के तहत पंजीकृत स्वयंसेवी संगठनों के माध्यम से दिव्यांग बच्चों को प्रारंभिक हस्तक्षेप, विशेष शिक्षा और पुनर्वास सेवाएं दी जाती हैं। एनजीओ दर्पण और ई-अनुदान पोर्टल से आवेदन होता है।",
        "What support does Deen Dayal Disabled Rehabilitation Scheme (DDRS) provide?",
        "DDRS provides grants to registered NGOs for early intervention and rehabilitation services for persons with disabilities through NGO Darpan and E-Anudaan.",
    ),
    (
        "clssmig",
        "मध्यम आय वर्ग (MIG) के लिए क्रेडिट लिंक्ड सब्सिडी योजना (CLSS) क्या है?",
        "जिन परिवारों के पास भारत में कहीं भी पक्का घर नहीं है, वे MIG-I (160 वर्ग मीटर) और MIG-II (200 वर्ग मीटर) कारपेट एरिया तक के घर के ऋण पर ब्याज सब्सिडी प्राप्त कर सकते हैं। आवेदन पीएएमएवाई से जुड़े बैंक में होता है।",
        "What is the Credit Linked Subsidy Scheme (CLSS) for Middle Income Group?",
        "MIG families without a pucca house anywhere in India can get housing loan interest subsidy for homes up to 160 sq.m (MIG-I) or 200 sq.m (MIG-II) through PMAY-linked banks.",
    ),
    (
        "acandabc",
        "एग्री-क्लिनिक और एग्री-बिजनेस सेंटर योजना (AC&ABC) में युवाओं को क्या सब्सिडी मिलती है?",
        "18 से 60 वर्ष के कृषि स्नातक युवाओं को मुफ्त प्रशिक्षण और कृषि व्यवसाय शुरू करने पर 36% (सामान्य) तथा 44% (महिला, एससी/एसटी और पहाड़ी राज्यों के लिए) कंपोजिट सब्सिडी मिलती है।",
        "What subsidy does the Agri-Clinics and Agri-Business Centres Scheme offer?",
        "Agriculture graduates aged 18-60 receive free training and 36% project cost subsidy (44% for women, SC/ST, and hill/NE states) to start agri-ventures.",
    ),
    (
        "cts-msde",
        "शिल्पकार प्रशिक्षण योजना (Craftsmen Training Scheme) में प्रवेश कैसे मिलता है?",
        "14 से 40 वर्ष के भारतीय नागरिक (ट्रेड अनुसार 8वीं से 12वीं पास) अपने नजदीकी आईटीआई (ITI) से आवेदन फॉर्म लेकर 6 माह से 2 वर्ष का एनसीवीटी प्रमाणित प्रशिक्षण ले सकते हैं।",
        "How can youth join the Craftsmen Training Scheme?",
        "Indian citizens aged 14-40 (8th-12th pass depending on trade) can apply offline at local ITIs for 6-month to 2-year NCVT vocational training.",
    ),
    (
        "cuy",
        "कॉयर उद्यमी योजना में खुद का उद्योग लगाने के लिए कितनी सब्सिडी मिलती है?",
        "18 वर्ष से अधिक उम्र के व्यक्ति नारियल रेशा (कॉयर) इकाई लगाने के लिए ₹10,00,000 तक के प्रोजेक्ट पर 40% सरकारी सब्सिडी और 55% बैंक ऋण प्राप्त कर सकते हैं। आवेदन कॉयर बोर्ड के क्षेत्रीय कार्यालय में होता है।",
        "How much subsidy is provided under Coir Udyami Yojana?",
        "Individuals over 18 setting up coir units up to ₹10,00,000 project cost get 40% subsidy and 55% bank credit (5% own contribution) via Coir Board offices.",
    ),
    (
        "bydbta",
        "शिल्पकारों के लिए बीमा योजना - डायरेक्ट बेनिफिट टू आर्टिजन (BYDBTA) क्या है?",
        "60 वर्ष या उससे अधिक आयु के पुरस्कृत/पंजीकृत हस्तशिल्प कारीगर जिनकी वार्षिक आय ₹1,00,000 से कम है, उन्हें अधिकतम ₹8,000 प्रति माह तक की सहायता नजदीकी हैंडीक्राफ्ट्स सर्विस सेंटर से मिलती है।",
        "What is Bima Yojana - Direct Benefit to Artisan (BYDBTA)?",
        "Master craftspersons aged 60+ with annual income up to ₹1,00,000 receive monthly allowance or grant up to ₹8,000/month via Handicrafts Service Centres.",
    ),
    (
        "dacsspostmsebcs",
        "आर्थिक रूप से पिछड़े वर्ग (EBC) के सामान्य श्रेणी के छात्रों के लिए पोस्ट-मैट्रिक छात्रवृत्ति क्या है?",
        "सामान्य वर्ग के आर्थिक रूप से पिछड़े (EBC) छात्र जो सरकारी संस्थानों में 10वीं के बाद पढ़ाई कर रहे हैं, वे नेशनल स्कॉलरशिप पोर्टल पर भरण-पोषण भत्ते के लिए आवेदन कर सकते हैं।",
        "What is the Dr. Ambedkar Post-Matric Scholarship for EBC students?",
        "General-category EBC students in recognized post-matric courses at government institutions can apply for maintenance allowance on the National Scholarship Portal.",
    ),
    (
        "csmsu",
        "विश्वविद्यालयों में SC/ST/OBC और अल्पसंख्यक छात्रों के लिए मुफ्त कोचिंग योजना कैसे काम करती है?",
        "UGC से मान्यता प्राप्त विश्वविद्यालय और कॉलेज इन वर्गों के छात्रों को प्रतियोगी परीक्षाओं और उच्च शिक्षा की तैयारी के लिए कोचिंग सुविधा देते हैं। छात्र अपने कॉलेज के प्राचार्य/रजिस्ट्रार से संपर्क कर सकते हैं।",
        "How does the University Coaching Scheme for SC/ST/OBC and Minority students work?",
        "UGC-recognized universities and colleges run coaching support for SC/ST/OBC (NCL) and minority students; applicants apply via their Registrar or Principal.",
    ),
    (
        "cbssc-tl",
        "अनुसूचित जाति के उद्यमियों के लिए NSFDC टर्म लोन योजना में कितना कर्ज मिलता है?",
        "अनुसूचित जाति के उद्यमियों को ₹50,00,000 तक के आय-सृजन प्रोजेक्ट की लागत का 95% तक टर्म लोन राज्य चैनलाइजिंग एजेंसी या बैंक के माध्यम से मिलता है।",
        "How much loan is available under Credit Based Schemes for SC - Term Loan?",
        "SC entrepreneurs can get term loans up to 95% of project cost for income-generating projects up to ₹50,00,000 via NSFDC channelizing agencies or banks.",
    ),
    (
        "deisrs",
        "दिव्यांग बच्चों (0-10 वर्ष) के लिए दिशा प्रारंभिक हस्तक्षेप योजना क्या है?",
        "राष्ट्रीय न्यास अधिनियम के अंतर्गत आने वाले 0-10 वर्ष के दिव्यांग बच्चों को दिशा केंद्रों में प्रतिदिन कम से कम 4 घंटे की डे-केयर, थेरेपी और माता-पिता को परामर्श दिया जाता है।",
        "What is the Disha Early Intervention Scheme for children with disabilities?",
        "Disha Centres provide at least 4 hours/day of daycare, therapies, and parent counselling for PwD children aged 0-10 covered under the National Trust Act.",
    ),
    (
        "chobcbg",
        "ओबीसी छात्र-छात्राओं के लिए छात्रावास निर्माण योजना क्या है?",
        "केंद्र सरकार ग्रामीण क्षेत्रों के ओबीसी लड़के और लड़कियों के लिए माध्यमिक व उच्च शिक्षा हेतु छात्रावास निर्माण में राज्य सरकारों और स्वायत्त संस्थानों को ₹3,00,000 से ₹3,50,000 प्रति सीट सहायता देती है।",
        "What is the scheme for Construction of Hostels for OBC Boys and Girls?",
        "It funds State/UT governments and central autonomous institutions ₹3,00,000-₹3,50,000 per hostel seat for rural OBC students.",
    ),
    (
        "aay",
        "झारखंड की अबुआ आवास योजना में पक्का मकान बनाने के लिए कितने पैसे मिलते हैं?",
        "झारखंड में कच्चे घरों में रहने वाले या बेघर परिवारों को 3 कमरे और रसोई वाला पक्का घर (31 वर्ग मीटर) बनाने के लिए ₹2,00,000 की आर्थिक सहायता और मनरेगा के तहत 95 दिनों की मजदूरी मिलती है। आवेदन ब्लॉक या जिला कार्यालय में होता है।",
        "How much financial aid is provided under Jharkhand's Abua Awas Yojana?",
        "Homeless or kutcha-house families in Jharkhand without prior PMAY/IAY housing get ₹2,00,000 plus 95 days of MGNREGA wages to build a 3-room pucca house via Block/District offices.",
    ),
    (
        "bany",
        "झारखंड की बिरसा आवास निर्माण योजना किसके लिए है और किस्तें कैसे मिलती हैं?",
        "झारखंड के ग्रामीण क्षेत्रों के आर्थिक रूप से कमजोर अनुसूचित जनजाति (ST) परिवारों को पक्का मकान बनाने के लिए तीन किस्तों में कुल ₹1,31,500 (₹40,000 + ₹75,000 + ₹16,500) मिलते हैं। आवेदन पंचायत या कल्याण कार्यालय से होता है।",
        "Who is eligible for Birsa Awas Nirman Yojana in Jharkhand and how are installments paid?",
        "Rural EWS Scheduled Tribe families in Jharkhand receive ₹1,31,500 in three installments (₹40,000, ₹75,000, ₹16,500) via Panchayat or Welfare offices.",
    ),
    (
        "csy",
        "झारखंड के निर्माण मजदूरों के लिए चिकित्सा सहायता योजना क्या है?",
        "झारखंड भवन एवं अन्य सन्निर्माण कर्मकार कल्याण बोर्ड में पंजीकृत 18-60 वर्ष के मजदूरों को 5 या अधिक कार्य दिवस अस्पताल में भर्ती रहने पर अधिकतम 40 कार्य दिवसों की अकुशल न्यूनतम मजदूरी के बराबर चिकित्सा सहायता मिलती है।",
        "What is Jharkhand's Chikitsa Sahayata Yojana for construction workers?",
        "JBOCWWB-registered workers aged 18-60 hospitalized for 5+ working days receive medical wage compensation up to 40 working days via the state labour portal.",
    ),
    (
        "ddukk-msc",
        "झारखंड में मेगा स्किल सेंटर (DDUKK) योजना का लाभ कौन उठा सकता है?",
        "झारखंड के बेरोजगार युवा अपने प्रखंड/जिला स्तर पर दीन दयाल उपाध्याय कौशल केंद्र में मुफ्त व्यावहारिक कौशल प्रशिक्षण प्राप्त कर सकते हैं।",
        "Who can benefit from DDUKK Mega Skill Centres in Jharkhand?",
        "Unemployed youth in Jharkhand can enroll in free practical skill training at DDUKK Mega Skill Centres.",
    ),
    (
        "imspesy",
        "राजस्थान की इंदिरा महिला शक्ति उद्यम प्रोत्साहन योजना में महिलाओं को कितना ऋण मिलता है?",
        "राजस्थान की 18+ वर्ष की स्थायी निवासी महिलाओं को व्यक्तिगत व्यवसाय के लिए ₹50,00,000 तक और महिला स्वयं सहायता समूहों को ₹1,00,00,000 तक का ऋण मिलता है, साथ में 25% मार्जिन मनी सहायता दी जाती है। आवेदन राजस्थान SSO पोर्टल से होता है।",
        "How much loan is available under Rajasthan's Indira Mahila Shakti Udyam Protsahan Yojana?",
        "Women residents aged 18+ in Rajasthan get up to ₹50 lakh (individuals) or ₹1 crore (SHGs) with 25% margin money via the Rajasthan SSO portal.",
    ),
    (
        "nsjbsy",
        "राजस्थान निर्माण श्रमिक जीवन व भविष्य सुरक्षा योजना में मजदूरों को क्या बीमा लाभ मिलता है?",
        "राजस्थान के पंजीकृत निर्माण श्रमिकों को PMSBY (₹12) के प्रीमियम की 100% प्रतिपूर्ति और PMJJBY प्रीमियम की 50% प्रतिपूर्ति सीधे बैंक खाते में मिलती है। आवेदन राजस्थान SSO पोर्टल से होता है।",
        "What insurance benefits does Rajasthan's Nirman Shramik Jeevan va Bhavishya Suraksha Yojana provide?",
        "Registered construction workers in Rajasthan get 100% reimbursement of PMSBY (₹12) and 50% reimbursement of PMJJBY premiums via the Rajasthan SSO portal.",
    ),
    (
        "agjy",
        "मध्य प्रदेश की अटल गृह ज्योति योजना में बिजली बिल पर क्या छूट मिलती है?",
        "मध्य प्रदेश के 1 किलोवाट तक के घरेलू बिजली उपभोक्ताओं को प्रति माह 150 यूनिट तक बिजली खपत पर सब्सिडी वाला कम बिल मिलता है। इसका लाभ बिलिंग सिस्टम से स्वतः लागू होता है।",
        "What electricity subsidy is given under Madhya Pradesh's Atal Graha Jyoti Yojana?",
        "MP domestic consumers with a 1 kW load using up to 150 units/month automatically receive subsidized electricity bills.",
    ),
    (
        "cmbocwhrs",
        "मध्य प्रदेश में ग्रामीण निर्माण मजदूरों के लिए मुख्यमंत्री आवास योजना में कितनी मदद मिलती है?",
        "म.प्र. के ग्रामीण क्षेत्रों में पंजीकृत 18-60 वर्ष के निर्माण मजदूरों (पिछले 12 माह में कम से कम 90 दिन कार्य) को मकान बनाने के लिए बोर्ड से ₹50,000 अनुदान और बैंक से ₹30,000 तक अतिरिक्त ऋण मिल सकता है। आवेदन जिला पंचायत सीईओ कार्यालय में होता है।",
        "How much housing aid do rural construction workers get in Madhya Pradesh?",
        "Registered MP rural construction workers aged 18-60 (90+ work days in 12 months) get ₹50,000 grant plus up to ₹30,000 bank loan via the District Panchayat CEO office.",
    ),
    (
        "cmbaocwump",
        "मध्य प्रदेश शहरी निर्माण श्रमिक आवास योजना के तहत कितनी सहायता मिलती है?",
        "मध्य प्रदेश के शहरी क्षेत्रों में पंजीकृत 18-60 वर्ष के निर्माण श्रमिकों को आवास के लिए केंद्र/राज्य अनुदान के साथ ₹1,00,000 की अतिरिक्त सहायता मिलती है। आवेदन नगर निगम या नगर पालिका कार्यालय में जमा होता है।",
        "What assistance is provided under MP Urban Construction Workers Housing Scheme?",
        "Registered urban construction workers aged 18-60 in MP receive ₹1,00,000 additional housing assistance via Municipal Corporation or Nagar Palika offices.",
    ),
    (
        "cmrpvls",
        "मध्य प्रदेश मुख्यमंत्री ग्रामीण पथ विक्रेता ऋण योजना में छोटे व्यापारियों को कितना लोन मिलता है?",
        "मध्य प्रदेश के ग्रामीण क्षेत्रों के छोटे रेहड़ी-पटरी विक्रेताओं और प्रवासी मजदूरों को बिना डिफ़ॉल्ट के आधार और समग्र आईडी के माध्यम से ₹10,000 तक की कार्यशील पूंजी ऋण व RSET प्रशिक्षण मिलता है। आवेदन स्ट्रीट वेंडर पोर्टल से होता है।",
        "How much working capital loan is given under MP Chief Minister Rural Path Vendor Loan Scheme?",
        "Rural small vendors in MP get up to ₹10,000 working capital loan and RSET training via the Street Vendor Portal using Aadhaar and Samagra ID.",
    ),
    (
        "bsymp",
        "मध्य प्रदेश की बाल शक्ति योजना में कुपोषित बच्चों का इलाज कैसे होता है?",
        "मध्य प्रदेश में 5 वर्ष से कम उम्र के गंभीर रूप से कुपोषित बच्चों को एनआरसी (NRC) में मुफ्त भर्ती, संतुलित आहार, दवाएं, जांच और परिवहन की सुविधा मिलती है। इसके लिए किसी दस्तावेज की जरूरत नहीं होती, आंगनवाड़ी/आशा कार्यकर्ता चिह्नित करती हैं।",
        "How does Madhya Pradesh's Bal Shakti Yojana treat malnourished children?",
        "Severely malnourished children under 5 in MP receive free NRC treatment, balanced diet, medicines, and transport without needing documents, identified by ANM/ASHA/AWW workers.",
    ),
    (
        "baepsicodouldwact",
        "मध्य प्रदेश में निर्माण स्थल पर दुर्घटना में मजदूर की मृत्यु होने पर परिवार को क्या सहायता मिलती है?",
        "MPBOCWWB में पंजीकृत निर्माण श्रमिक के आश्रित परिवार को अंत्येष्टि के लिए ₹3,000 और कार्यस्थल दुर्घटना मृत्यु पर ₹4,00,000 (स्थायी विकलांगता पर ₹2,00,000) की अनुग्रह राशि जिला पंचायत या नगर निकाय के माध्यम से मिलती है।",
        "What relief is given to a construction worker's family on site accident death in MP?",
        "Registered MP construction workers' legal heirs get ₹3,000 funeral aid plus ₹4,00,000 ex-gratia for accidental death (₹2,00,000 for permanent disability).",
    ),
    (
        "aksmsy",
        "छत्तीसगढ़ असंगठित कर्मकार सिलाई मशीन सहायता योजना किसे मिलती है?",
        "छत्तीसगढ़ श्रम बोर्ड में पंजीकृत 18 से 50 वर्ष की असंगठित महिला कामगार जो सिलाई-कढ़ाई या बुनाई का काम करती हैं, उन्हें श्रम विभाग की वेबसाइट से आवेदन करने पर मुफ्त सिलाई मशीन मिलती है।",
        "Who gets a sewing machine under Chhattisgarh's Asangathit Karmakaar Silai Machine Sahayata Yojana?",
        "Registered unorganized women workers aged 18-50 engaged in tailoring/embroidery/weaving in Chhattisgarh receive a sewing machine via the state labour portal.",
    ),
    (
        "akgbcsy",
        "छत्तीसगढ़ में असंगठित मजदूरों को गंभीर बीमारी के इलाज के लिए कितने रुपये मिलते हैं?",
        "छत्तीसगढ़ असंगठित कर्मकार राज्य सामाजिक सुरक्षा बोर्ड में कम से कम 90 दिनों से पंजीकृत 18-60 वर्ष के श्रमिकों को किडनी, कैंसर, सिकल सेल, हृदय रोग या लकवा जैसी गंभीर बीमारियों के लिए ₹50,000 तक चिकित्सा सहायता मिलती है।",
        "How much medical aid do unorganized workers in Chhattisgarh get for serious illnesses?",
        "Registered unorganized workers aged 18-60 (90+ days registered) in Chhattisgarh get up to ₹50,000 for treating cancer, kidney, heart disease, sickle cell anemia, AIDS, or paralysis.",
    ),
    (
        "dmcsy",
        "छत्तीसगढ़ दुर्घटना में चिकित्सा सहायता योजना में निर्माण मजदूरों को क्या लाभ है?",
        "छत्तीसगढ़ के स्थायी निवासी और कम से कम 90 दिन से पंजीकृत निर्माण श्रमिकों को दुर्घटना में इलाज के लिए ₹20,000 या वास्तविक खर्च (जो कम हो) सीएससी केंद्र या श्रम कार्यालय के माध्यम से मिलता है।",
        "What benefit does Chhattisgarh's Durghatana Mein Chikitsa Sahaayata Yojana offer?",
        "Registered Chhattisgarh construction workers (90+ days) receive up to ₹20,000 or actual medical expenses for accident treatment via CSC or labour offices.",
    ),
    (
        "ddmcs",
        "छत्तीसगढ़ की दाई दीदी मोबाइल क्लिनिक योजना के लिए आवेदन कैसे करें?",
        "दाई दीदी क्लिनिक योजना में छत्तीसगढ़ की महिलाओं को किसी आवेदन की आवश्यकता नहीं है। मोबाइल मेडिकल क्लिनिक कैंप के माध्यम से महिलाओं को घर के पास ही मुफ्त जांच, परामर्श और दवाएं मिलती हैं।",
        "How do women apply for Chhattisgarh's Dai Didi Mobile Clinic Scheme?",
        "No application is needed; female residents of Chhattisgarh receive free checkups, consultations, and medicines at doorstep mobile clinic camps.",
    ),
    (
        "etsy",
        "छत्तीसगढ़ ई-ठेला सहायता योजना में हाथ ठेला चलाने वाले मजदूरों को क्या मदद मिलती है?",
        "छत्तीसगढ़ श्रम बोर्ड में पंजीकृत 18-50 वर्ष के ठेला चालक श्रमिकों को ई-ठेला लेने के लिए ₹30,000 का सरकारी अनुदान मिलता है, जिसमें ₹10,000 स्वयं का योगदान और शेष राशि बैंक ऋण होती है।",
        "What help do hand-cart workers get under Chhattisgarh's E-Thela Sahaayata Yojana?",
        "Registered unorganized cart workers aged 18-50 in Chhattisgarh receive a ₹30,000 grant alongside ₹10,000 self-contribution and bank loan for an e-Thela.",
    ),
    (
        "dayalu",
        "हरियाणा की दयालु (DAYALU) योजना में परिवार को कितनी आर्थिक सहायता मिलती है?",
        "हरियाणा के जिन परिवारों की परिवार पहचान पत्र (PPP) में सत्यापित वार्षिक आय ₹1.80 लाख से कम है, उन्हें सदस्य की मृत्यु या स्थायी विकलांगता पर आयु के अनुसार ₹1 लाख से ₹5 लाख तक की सहायता मिलती है।",
        "How much financial assistance does Haryana's DAYALU scheme provide?",
        "Haryana families with verified PPP annual income under ₹1.80 lakh receive ₹1 lakh to ₹5 lakh (by age bracket) on a member's death or permanent disability via the DAYALU portal.",
    ),
    (
        "aphhbocwwb",
        "हरियाणा निर्माण श्रमिक आवास खरीद सहायता योजना में बिना ब्याज कितना लोन मिलता है?",
        "हरियाणा भवन एवं अन्य सन्निर्माण कर्मकार कल्याण बोर्ड (HBOCWWB) में कम से कम 5 साल से पंजीकृत और 52 वर्ष से कम उम्र के श्रमिकों को घर खरीदने या बनाने के लिए ₹2,00,000 तक का ब्याज-मुक्त ऋण मिलता है।",
        "How much interest-free housing loan do Haryana construction workers get?",
        "HBOCWWB workers with 5+ years membership and age up to 52 get up to ₹2,00,000 interest-free loan for purchasing or building a house via the Haryana Labour portal.",
    ),
    (
        "elshrwcd",
        "हरियाणा महिला विकास निगम की शिक्षा ऋण योजना में छात्राओं को क्या फायदा होता है?",
        "हरियाणा की निवासी छात्राओं को देश या विदेश में उच्च व तकनीकी शिक्षा के लिए बैंक शिक्षा ऋण पर 5% प्रति वर्ष ब्याज सब्सिडी दी जाती है, इसमें आय की कोई सीमा नहीं है। आवेदन अंत्योदय-सरल पोर्टल पर होता है।",
        "What benefit does Haryana Women Development Corporation's Education Loan Scheme offer?",
        "Haryana domicile female students pursuing higher education in India or abroad get a 5% annual interest subsidy with no income limit via Antyodaya-SARAL.",
    ),
    (
        "elpd",
        "हरियाणा में दिव्यांग छात्रों को पढ़ाई के लिए कितना शिक्षा ऋण मिल सकता है?",
        "हरियाणा के 40% से अधिक दिव्यांग स्थायी निवासियों (आयु 18-55 वर्ष) को भारत और विदेश में व्यावसायिक व तकनीकी शिक्षा के लिए ₹50 लाख तक का शिक्षा ऋण saralharyana.gov.in से मिल सकता है।",
        "How much education loan is available for persons with disabilities in Haryana?",
        "Haryana residents with 40%+ disability aged 18-55 can get education loans up to ₹50 lakh for professional/technical studies via saralharyana.gov.in.",
    ),
    (
        "dfshsfdc",
        "हरियाणा डेयरी फार्मिंग योजना (HSFDC) में एससी वर्ग के बीपीएल परिवारों को कितनी सब्सिडी मिलती है?",
        "हरियाणा के अनुसूचित जाति के बीपीएल परिवार जिनकी वार्षिक आय ₹1,80,000 तक है, उन्हें ₹1,50,000 तक के डेयरी प्रोजेक्ट पर 50% (अधिकतम ₹10,000) सब्सिडी और शेष बैंक ऋण मिलता है।",
        "What subsidy does Haryana's HSFDC Dairy Farming Scheme provide?",
        "Haryana SC BPL families with annual income up to ₹1,80,000 get 50% subsidy (max ₹10,000) plus bank loan for dairy projects up to ₹1,50,000.",
    ),
    (
        "dak",
        "दिल्ली आरोग्य कोष (DAK) योजना से सरकारी अस्पताल में इलाज के लिए कितनी मदद मिलती है?",
        "पिछले 3 वर्षों से दिल्ली में रहने वाले वे मरीज जिनकी पारिवारिक आय ₹3 लाख प्रति वर्ष तक है, वे दिल्ली या केंद्र सरकार के अस्पतालों में इलाज के लिए ₹5 लाख तक की वित्तीय सहायता पा सकते हैं।",
        "How much medical aid does Delhi Arogya Kosh (DAK) provide?",
        "Delhi residents (3+ years) with family income up to ₹3 lakh/year get up to ₹5 lakh financial assistance for treatment in Delhi/Central government hospitals.",
    ),
    (
        "dan",
        "दिल्ली आरोग्य निधि (DAN) और राशन कार्ड धारकों के लिए इलाज की क्या सुविधा है?",
        "राष्ट्रीय खाद्य सुरक्षा कार्ड धारक जो कम से कम 3 वर्षों से दिल्ली के निवासी हैं, उन्हें दिल्ली के सरकारी अस्पतालों में बीमारियों के इलाज के लिए ₹1.5 लाख तक की सहायता मिलती है।",
        "What treatment aid is available under Delhi Arogya Nidhi (DAN)?",
        "Delhi residents (3+ years) holding National Food Security Cards receive up to ₹1.5 lakh for treatment in Delhi Government hospitals.",
    ),
    (
        "dsy",
        "दिल्ली स्वरोजगार योजना (DSY) में छोटा व्यापार शुरू करने के लिए कितने प्रतिशत ब्याज पर लोन मिलता है?",
        "दिल्ली में 5 साल से रह रहे 18-50 वर्ष के SC, ST, OBC और अल्पसंख्यक नागरिक (वार्षिक आय ₹2,00,000 तक) को सब्जी/फल दुकान, डेयरी या सिलाई आदि के लिए 6% वार्षिक ब्याज पर ₹5,00,000 तक का ऋण मिलता है।",
        "What loan terms are offered under Dilli Swarojgar Yojna (DSY)?",
        "SC/ST/OBC/Minority residents of Delhi (5+ years, aged 18-50, income up to ₹2,00,000) get loans up to ₹5,00,000 at 6% interest via DSFDC offices.",
    ),
]


def main() -> None:
    meta_path = Path("data/seed/source_schemes_metadata.json")
    if not meta_path.exists():
        raise FileNotFoundError("Run scripts/fetch_seed_data.py first.")
    metadata = json.loads(meta_path.read_text(encoding="utf-8"))
    by_slug = {item["slug"]: item for item in metadata}

    missing = [row[0] for row in CURATED_50 if row[0] not in by_slug]
    if missing:
        raise ValueError(f"Slugs missing from metadata: {missing}")

    hi_csv = Path("data/seed/seed_civic_schemes_hi.csv")
    bilingual_csv = Path("data/seed/seed_civic_schemes_hi_bilingual.csv")

    with hi_csv.open("w", encoding="utf-8", newline="") as f_hi, bilingual_csv.open(
        "w", encoding="utf-8", newline=""
    ) as f_bi:
        w_hi = csv.writer(f_hi)
        w_bi = csv.writer(f_bi)

        w_hi.writerow(["prompt", "completion"])
        w_bi.writerow(
            [
                "slug",
                "scheme_name",
                "state",
                "category",
                "prompt",
                "completion",
                "english_prompt",
                "english_completion",
                "official_url",
                "source_dataset",
                "license",
            ]
        )

        for slug, hi_p, hi_c, en_p, en_c in CURATED_50:
            meta = by_slug[slug]
            w_hi.writerow([hi_p, hi_c])
            w_bi.writerow(
                [
                    slug,
                    meta["name"],
                    meta["state"],
                    meta["category"],
                    hi_p,
                    hi_c,
                    en_p,
                    en_c,
                    meta.get("official_url") or meta.get("apply_url") or "",
                    meta["source_dataset"],
                    meta["license"],
                ]
            )

    print(f"Wrote {len(CURATED_50)} Hindi rows to {hi_csv} and {bilingual_csv}")


if __name__ == "__main__":
    main()
