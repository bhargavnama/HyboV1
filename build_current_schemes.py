#!/usr/bin/env python3
"""
Official Current Telangana Government Schemes Knowledge Base (Present Administration)
Strictly features current schemes, Six Guarantees (Praja Palana / Abhaya Hastham),
Rythu Runa Mafi 2024, Indira Mahila Shakti, Young India Skill University, and related current policies.
Excludes all legacy schemes from the past administration.
"""

import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

CURRENT_GOVERNMENT_SCHEMES = [
  {
    "scheme_name": "Mahalakshmi Scheme (Six Guarantees)",
    "department": "Transport, Roads & Buildings and Civil Supplies",
    "category": "Six Guarantees / Women Welfare & Mobility",
    "objective": "Flagship Guarantee providing complete mobility, financial autonomy, and monthly household fuel relief to women across Telangana.",
    "eligibility_criteria": [
      "Permanent resident / domicile of Telangana State.",
      "Applicable to girls, women of all age groups, and transgender individuals residing in Telangana.",
      "For financial aid (₹2,500/month) and LPG subsidy (₹500): Household must hold an active Food Security Card (White Ration Card).",
      "Family annual income must be within verified BPL limits via Praja Palana database."
    ],
    "benefits": [
      "100% free travel in TGSRTC Palle Velugu and Express buses anywhere within Telangana state borders.",
      "Monthly financial grant of ₹2,500 transferred directly via DBT to the woman head of the family.",
      "Domestic LPG cooking gas cylinder refills provided at a subsidized price of ₹500 per cylinder."
    ],
    "application_process": [
      "Free Bus Travel: Present any government photo ID with Telangana address (Aadhaar, Voter ID, Driving License) to the bus conductor for zero-fare ticket.",
      "₹2,500 Grant & ₹500 Gas Cylinder: Submit Praja Palana application form during village/ward sabhas or at nearest MeeSeva center.",
      "Field verification by Panchayat Secretary / Ward Officer and linkage with Aadhaar-seeded bank account."
    ],
    "required_documents": [
      "Aadhaar Card of the woman applicant",
      "Food Security Card (White Ration Card)",
      "LPG Consumer Connection Number & Gas Passbook",
      "Aadhaar-seeded Bank Account Passbook with IFSC",
      "Passport size photographs"
    ]
  },
  {
    "scheme_name": "Rythu Bharosa (Six Guarantees - Replaced Rythu Bandhu)",
    "department": "Agriculture & Farmers Welfare",
    "category": "Six Guarantees / Agriculture & Farmer Investment Support",
    "objective": "Flagship agricultural guarantee providing enhanced seasonal crop investment support to genuine landholding farmers, registered tenant farmers, and rural farm laborers.",
    "eligibility_criteria": [
      "Farmers owning cultivable agricultural land recorded in the Dharani / RoR portal.",
      "Tenant farmers verified and registered with the Department of Agriculture.",
      "Landless rural farm laborers possessing active MGNREGS job cards.",
      "Excludes non-cultivated hill tracts, commercial layouts, and real estate lands."
    ],
    "benefits": [
      "Financial assistance of ₹15,000 per acre per year for landholding farmers and tenant farmers (disbursed in two installments: ₹7,500 for Kharif and ₹7,500 for Rabi).",
      "Financial assistance of ₹12,000 per year for landless agricultural farm laborers.",
      "Paddy bonus of ₹500 per quintal over the central Minimum Support Price (MSP) for fine paddy varieties (Sanna Biyyam)."
    ],
    "application_process": [
      "Verified through the Praja Palana database and Agriculture Department ground surveys.",
      "New patta holders and tenant farmers apply via Praja Palana or local Agriculture Extension Officer (AEO) office.",
      "Direct bank transfer (DBT) credited via RBI e-Kuber into Aadhaar-linked bank accounts."
    ],
    "required_documents": [
      "Dharani Digital Pattadar Passbook / Land Record Extract",
      "Aadhaar Card of the farmer",
      "Aadhaar-linked Bank Passbook (NPCI mapped)",
      "Tenant farmer agreement / tenancy certificate (for tenant farmers)",
      "MGNREGS Job Card (for landless farm laborers)"
    ]
  },
  {
    "scheme_name": "Gruha Jyothi Scheme (Six Guarantees)",
    "department": "Energy Department (TSSPDCL & TSNPDCL)",
    "category": "Six Guarantees / Energy & Power Subsidy",
    "objective": "Flagship guarantee providing free domestic power up to 200 units every month to all eligible poor and middle-class households in Telangana.",
    "eligibility_criteria": [
      "Domestic household electricity consumer with a valid Unique Service Connection Number under TSSPDCL or TSNPDCL.",
      "Must possess an active Telangana Food Security Card (White Ration Card).",
      "Average monthly domestic electricity consumption must not exceed 200 units (evaluated based on past 12-month billing pattern)."
    ],
    "benefits": [
      "Up to 200 units of domestic electricity supplied completely free every month.",
      "Zero monthly electricity bills generated for domestic consumption within 200 units.",
      "Automatic zero-bill generation applied directly on consumer meters without requiring upfront payment."
    ],
    "application_process": [
      "Submitted via Praja Palana application or at local DISCOM customer service centers.",
      "DISCOM links consumer service connection number with Civil Supplies ration card database.",
      "Meter readers issue 'Zero Electricity Bills' upon monthly on-site meter reading."
    ],
    "required_documents": [
      "Latest Domestic Electricity Bill showing Consumer Service Connection Number",
      "Aadhaar Card of the consumer",
      "Food Security Card (White Ration Card)",
      "Mobile number linked to the service connection"
    ]
  },
  {
    "scheme_name": "Indiramma Indlu (Six Guarantees Housing Scheme)",
    "department": "Telangana State Housing Corporation Limited",
    "category": "Six Guarantees / Housing & Urban/Rural Infrastructure",
    "objective": "Flagship guarantee to ensure every homeless and economically weaker family receives permanent, dignified pucca housing across all assembly constituencies.",
    "eligibility_criteria": [
      "Permanent resident of Telangana belonging to EWS, BPL, SC, ST, or BC communities.",
      "Must not own a permanent pucca concrete house anywhere in the state.",
      "Must hold a valid Food Security Card (White Ration Card).",
      "Special priority allocated to families of Telangana statehood martyrs, statehood activists, and female-headed households."
    ],
    "benefits": [
      "Financial assistance of ₹5,00,000 in milestone-linked installments for families owning residential house plots to construct a permanent house.",
      "Free residential house plot plus ₹5,00,000 construction grant for houseless and landless poor families.",
      "Sanction of 3,500 houses per assembly constituency in each sanction phase across all 119 constituencies."
    ],
    "application_process": [
      "Submit application through Praja Palana or at Gram Panchayat / Municipal Ward Office.",
      "Field verification by Housing Department engineers and revenue officials to verify land and homelessness.",
      "Stage-by-stage geo-tagged verification (Basement, Plinth, Roof, Completion) with direct bank transfer of funds."
    ],
    "required_documents": [
      "Aadhaar Card of applicant and spouse",
      "Food Security Card (White Ration Card)",
      "Registered plot title deed / possession certificate (if owning a plot)",
      "Bank Account Passbook (Aadhaar-linked)",
      "MeeSeva Income and Caste Certificate",
      "Site photograph"
    ]
  },
  {
    "scheme_name": "Yuva Vikasam (Six Guarantees - Vidya Bharosa)",
    "department": "Higher Education & School Education",
    "category": "Six Guarantees / Youth, Higher Education & Skill Development",
    "objective": "Flagship guarantee to finance higher education, technical degrees, and competitive examination coaching for youth from underprivileged backgrounds.",
    "eligibility_criteria": [
      "Students native to Telangana pursuing professional degrees (Engineering, Medicine, Pharmacy, Management) or diploma/degree programs.",
      "Youth preparing for national and state competitive examinations (TSPSC, UPSC, Banking, SSC, Police).",
      "Family annual income within prescribed limits for scholarship eligibility."
    ],
    "benefits": [
      "Vidya Bharosa Card worth up to ₹5,00,000 for students to cover college tuition fees, academic supplies, and competitive coaching fees.",
      "Establishment of Telangana International Schools in every mandal headquarters.",
      "Specialized state-funded coaching modules and financial stipends for state and central recruitment exams."
    ],
    "application_process": [
      "Online registration through the Telangana State Higher Education / ePASS portal.",
      "Verification of academic credentials, college admission allotment order, and bonafide certificate by college nodal officers.",
      "Issuance of digital Vidya Bharosa card linked to student DBT account."
    ],
    "required_documents": [
      "Student Aadhaar Card",
      "College Admission Allotment Order and Bonafide Certificate",
      "SSC, Intermediate, and Degree Marks Memos",
      "Income Certificate issued by Tahsildar",
      "Caste Certificate (for SC/ST/BC/Minority students)",
      "Student Bank Account Passbook"
    ]
  },
  {
    "scheme_name": "Cheyutha Pension Scheme (Six Guarantees)",
    "department": "Panchayat Raj & Rural Development and Municipal Administration",
    "category": "Six Guarantees / Social Security & Pensions",
    "objective": "Flagship guarantee providing enhanced monthly social security pensions to secure financial dignity and healthcare for elderly, widows, and vulnerable citizens.",
    "eligibility_criteria": [
      "Old Age Pension: Individuals aged 57 years and above belonging to BPL households.",
      "Widow Pension: Widowed women aged 18 years and above with no earning adult son in the family.",
      "Disabled Pension: Persons with 40% or more disability certified by SADAREM.",
      "Specific vulnerable vocational groups: Handloom weavers (50+ years), Toddy tappers (50+ years), Beedi workers, Single women, HIV/AIDS and Filaria patients."
    ],
    "benefits": [
      "Monthly social security pension of ₹4,000 for Old Age, Widows, Weavers, Toddy Tappers, Single Women, and Beedi workers.",
      "Monthly pension of ₹6,000 for Persons with Severe Disabilities (PWD).",
      "Disbursement on the 1st of every month via direct bank transfer (DBT) or biometric post office micro-ATMs."
    ],
    "application_process": [
      "Apply through the Praja Palana application or at local Gram Panchayat / Municipal Ward Office / MeeSeva.",
      "Door-to-door verification by MPDO / Municipal Commissioner field verification teams.",
      "District Collector approves sanction list; monthly disbursement via direct bank credit."
    ],
    "required_documents": [
      "Aadhaar Card",
      "Age proof (Birth Certificate, Voter ID, School Leaving Certificate, or Medical Board Age Certificate)",
      "Food Security Card (White Ration Card)",
      "SADAREM Disability Certificate (for disability pension)",
      "Death Certificate of spouse (for widow pension)",
      "Bank or Post Office savings account passbook",
      "Artisan / Weaver / Tapper Society membership card (where applicable)"
    ]
  },
  {
    "scheme_name": "Rajiv Aarogyasri Health Scheme (Enhanced ₹10 Lakh Coverage)",
    "department": "Health, Medical & Family Welfare",
    "category": "Six Guarantees / Healthcare & Catastrophic Medical Insurance",
    "objective": "Comprehensive universal health insurance enhanced to ₹10,00,000 per family per year to guarantee cashless treatment for secondary and tertiary medical conditions.",
    "eligibility_criteria": [
      "All families holding a valid Telangana Food Security Card (White Ration Card).",
      "Permanent residents of Telangana.",
      "Applicable for secondary and tertiary care medical and surgical procedures across 1,672+ packages."
    ],
    "benefits": [
      "Cashless medical and surgical coverage doubled to ₹10,00,000 per family per year.",
      "Free inpatient hospital bed, diagnostics, surgeries, post-operative medication for 10 days, and food/transport allowance.",
      "Cashless treatment at empanelled private super-specialty hospitals and government teaching hospitals."
    ],
    "application_process": [
      "Direct walk-in to any empanelled hospital or government hospital with Ration Card and Aadhaar Card.",
      "Aarogyamithra desk at hospital verifies identity, logs pre-authorization request with Aarogyasri Health Care Trust.",
      "Trust medical team approves cashless electronic pre-authorization within 24 hours (immediate for emergencies)."
    ],
    "required_documents": [
      "Aarogyasri Health Card / Telangana Food Security Card",
      "Aadhaar Card of the patient and family head",
      "Medical diagnostic reports indicating the condition",
      "Referral letter from Government PHC/CHC (if applicable)"
    ]
  },
  {
    "scheme_name": "Rythu Runa Mafi 2024 (Crop Loan Waiver up to ₹2,00,000)",
    "department": "Agriculture & Farmers Welfare and Finance Department",
    "category": "Agricultural Debt Relief & Credit Renewal",
    "objective": "Historic farm loan waiver executed by the present administration to free farmers from institutional bank debt up to ₹2,00,000 per family.",
    "eligibility_criteria": [
      "Farmers who availed short-term agricultural crop loans up to ₹2,00,000 from commercial banks, cooperative banks, or Regional Rural Banks (RRBs) in Telangana.",
      "Loan sanctioned or renewed between December 12, 2018, and December 9, 2023.",
      "One loan account per farmer family covered based on Civil Supplies ration card deduplication."
    ],
    "benefits": [
      "100% waiver of crop loans up to ₹2,00,000 per farmer family.",
      "Implemented in three transparent phases: Phase 1 (up to ₹1,00,000), Phase 2 (up to ₹1,50,000), Phase 3 (up to ₹2,00,000).",
      "Direct electronic clearance credited into the farmer's bank loan account, restoring pristine credit scores and fresh loan eligibility.",
      "Zero loan deduction or interest burden on the farmer family."
    ],
    "application_process": [
      "Lending banks upload crop loan account data linked with Aadhaar and Dharani passbooks to the State Crop Loan Waiver Portal.",
      "Automated validation against Civil Supplies family ration card records.",
      "Direct settlement funds credited to the loan account by the State Finance Department."
    ],
    "required_documents": [
      "Aadhaar Card of the farmer",
      "Bank Crop Loan Passbook / Account Number",
      "Dharani Pattadar Passbook / Land Record",
      "Food Security Card"
    ]
  },
  {
    "scheme_name": "Indira Mahila Shakti Scheme",
    "department": "Panchayat Raj & Rural Development (SERP / MEPMA)",
    "category": "Women SHG Empowerment & Mega Enterprise Creation",
    "objective": "Transforming 1 crore women in Self-Help Groups (SHGs) into successful commercial entrepreneurs over 5 years with a target business turnover of ₹1 lakh crore.",
    "eligibility_criteria": [
      "Active women members of Self-Help Groups (SHGs) under SERP (rural) or MEPMA (urban) in Telangana.",
      "SHG maintaining regular thrift savings and active bank linkage."
    ],
    "benefits": [
      "Zero-interest loans (Vaddi Leni Runalu) with bank loan linkages up to ₹1,00,000 crore targeted over 5 years.",
      "Government business contracts entrusted to SHGs: school uniform stitching, managing canteens in collectorates and hospitals, and operating solar power plants.",
      "Allotment of TGSRTC bus fleet management and operations to women SHG collectives.",
      "State-funded group life and accidental insurance policy for 1 crore SHG women with ₹10,00,000 accidental cover and ₹2,00,000 natural death cover."
    ],
    "application_process": [
      "SHGs apply through their Village Organization (VO) / Slum Level Federation (SLF).",
      "Credit and enterprise proposal forwarded via the Stree Nidhi mobile application.",
      "Electronic sanction and direct bank transfer into the SHG group bank account."
    ],
    "required_documents": [
      "Aadhaar Card of SHG members",
      "SHG Group Bank Passbook",
      "VO / SLF Loan Resolution Copy",
      "Food Security Card"
    ]
  },
  {
    "scheme_name": "Young India Skill University",
    "department": "Industries & Commerce and ITE&C",
    "category": "Youth Skill Development & Industry-Aligned Employment",
    "objective": "Pioneering university established under Public-Private Partnership (PPP) model chaired by industrial leaders to train 20,000 youth annually in high-demand industrial and tech domains.",
    "eligibility_criteria": [
      "Youth, students, and diploma/degree graduates native to Telangana.",
      "Open to high school graduates, ITI, polytechnic, engineering, and general degree holders."
    ],
    "benefits": [
      "Curriculum designed directly by top industry leaders in 17 identified sectors: Healthcare, Artificial Intelligence, Automotive, Logistics, Banking & Financial Services, Construction, and Green Energy.",
      "Guaranteed internship and employment placement linkages with partner corporations.",
      "Subsidized course fees and state scholarships for SC, ST, BC, and EWS students.",
      "Modern campus equipped with state-of-the-art labs and simulation centers."
    ],
    "application_process": [
      "Apply online through the Young India Skill University portal.",
      "Aptitude assessment and screening for domain selection.",
      "Admission offer and enrollment with industry partner mentorship."
    ],
    "required_documents": [
      "Aadhaar Card",
      "Educational Certificates (SSC / Intermediate / Degree / Diploma)",
      "Telangana Nativity Certificate",
      "Caste / Income Certificate (where applicable)"
    ]
  },
  {
    "scheme_name": "Young India Integrated Residential Schools",
    "department": "Scheduled Castes, Scheduled Tribes, BC & Minority Welfare Departments",
    "category": "Integrated Premier Education & Social Harmony",
    "objective": "Constructing world-class, state-of-the-art integrated residential school campuses in every assembly constituency accommodating SC, ST, BC, and Minority students together to dismantle social divides.",
    "eligibility_criteria": [
      "Students belonging to SC, ST, BC, and Minority communities native to Telangana.",
      "Admission from Class 5 onwards through state-level Common Entrance Test (CET)."
    ],
    "benefits": [
      "Modern 20 to 25-acre international-standard residential school campus with modern academic blocks, digital smart classrooms, sports complexes, and hygienic hostels.",
      "100% free English-medium education, boarding, lodging, uniforms, textbooks, and nutritious meals.",
      "Integrated social environment where students from diverse communities study and reside together.",
      "Specialized coaching for national entrance exams (IIT-JEE, NEET, NDA, CLAT)."
    ],
    "application_process": [
      "Online application through the state residential schools entrance portal.",
      "Appear for the common entrance examination.",
      "Seat counseling and school allotment based on merit and statutory reservation quotas."
    ],
    "required_documents": [
      "Student Aadhaar Card",
      "MeeSeva Caste and Income Certificates",
      "Transfer Certificate (TC) and previous class progress card",
      "Passport size photographs"
    ]
  },
  {
    "scheme_name": "Rajiv Gandhi Civils Abhayahastam Scheme",
    "department": "Higher Education and Singareni Collieries / TGPSC",
    "category": "Competitive Exam Mentorship & Civil Services Financial Incentive",
    "objective": "To encourage and support candidates from Telangana preparing for the Union Public Service Commission (UPSC) Civil Services Examination.",
    "eligibility_criteria": [
      "Candidates native to Telangana who successfully clear the UPSC Civil Services Preliminary examination.",
      "Family annual income under ₹8,00,000.",
      "Applicable for candidates preparing to appear for the UPSC Civil Services Main Examination."
    ],
    "benefits": [
      "One-time direct financial cash incentive of ₹1,00,000 (One Lakh) credited to the candidate's bank account.",
      "Assistance for purchasing reference books, study material, test series, and accommodation during Mains preparation.",
      "Free access to State Central Library digital reading rooms and special mentoring sessions by serving IAS and IPS officers."
    ],
    "application_process": [
      "Apply online on the Department of Higher Education / Singareni portal after UPSC Prelims result declaration.",
      "Upload UPSC Prelims admit card, scorecard, and Telangana nativity certificate.",
      "Verification by nodal committee and direct electronic transfer of ₹1,00,000."
    ],
    "required_documents": [
      "UPSC Civil Services Prelims Admit Card and Official Result Scorecard",
      "Aadhaar Card",
      "Telangana Nativity / Residence Certificate",
      "Income Certificate",
      "Bank Account Passbook with IFSC"
    ]
  },
  {
    "scheme_name": "Praja Vani & Praja Palana Public Grievance Redressal",
    "department": "General Administration Department (GAD)",
    "category": "Transparent Public Governance & Grievance Redressal",
    "objective": "Direct, accessible, and accountable public grievance redressal conducted at Mahatma Jyotirao Phule Praja Bhavan to resolve citizens' problems in a time-bound manner.",
    "eligibility_criteria": [
      "Open to all citizens and residents of Telangana.",
      "No restriction on grievance type (land disputes, pension delay, health aid, welfare schemes, municipal issues)."
    ],
    "benefits": [
      "Citizens can directly submit petitions to ministers, senior IAS officers, and department heads every Tuesday and Friday from 10:00 AM to 1:00 PM at Praja Bhavan.",
      "Dedicated computer token generated with a Unique Grievance Tracking Number and SMS confirmation sent to petitioner.",
      "Mandatory time-bound departmental resolution tracked digitally by the Chief Minister's Office (CMO).",
      "Dedicated desks for differently-abled and senior citizens with priority token issuance."
    ],
    "application_process": [
      "Walk-in to Praja Bhavan, Begumpet, Hyderabad on Tuesdays or Fridays, or submit at District Collectorate Praja Vani on Mondays.",
      "Obtain token, present petition to concerned department officer, and collect acknowledgment receipt.",
      "Track grievance status online using token number via the Praja Vani web portal."
    ],
    "required_documents": [
      "Grievance petition written in Telugu, English, or Urdu",
      "Aadhaar Card / Photo ID of the petitioner",
      "Supporting documentation related to the grievance"
    ]
  },
  {
    "scheme_name": "Fine Rice (Sanna Biyyam) Free PDS Distribution Scheme",
    "department": "Consumer Affairs, Food & Civil Supplies",
    "category": "Food Security & Nutrition",
    "objective": "Replacing coarse rice with premium quality fine rice (Sanna Biyyam) across the Public Distribution System (PDS) and welfare hostels to enhance dietary health and curb grain recycling.",
    "eligibility_criteria": [
      "All active Food Security Card (White Ration Card) holders across all 33 districts of Telangana.",
      "Students residing in government welfare hostels, residential schools (Gurukulams), and Anganwadis."
    ],
    "benefits": [
      "Free monthly distribution of premium quality, aromatic fine rice (Sanna Biyyam) to every eligible household (6 kg per person per month).",
      "100% fine rice served in mid-day meals across all government schools and social welfare residential hostels.",
      "High nutritional value, superior taste, and elimination of rice wastage."
    ],
    "application_process": [
      "Collection at local Fair Price Shop (ration shop) using electronic Point of Sale (ePoS) machine.",
      "Biometric fingerprint or IRIS authentication by any family member listed on the ration card."
    ],
    "required_documents": [
      "Food Security Card (White Ration Card)",
      "Aadhaar Card for biometric ePoS verification"
    ]
  },
  {
    "scheme_name": "TGSRTC Free Travel & Green Fleet Rebranding",
    "department": "Transport, Roads & Buildings",
    "category": "Public Transport Modernization & Sustainable Mobility",
    "objective": "Transforming state public road transport through complete zero-fare bus travel for women under Mahalakshmi and transition to zero-emission electric buses.",
    "eligibility_criteria": [
      "All girls, women, and transgender persons resident in Telangana.",
      "Valid for all routes within Telangana state borders in Palle Velugu, Express, City Ordinary, and Metro Express buses."
    ],
    "benefits": [
      "Complete zero-fare ticket issued on-board for women across all TGSRTC non-AC buses.",
      "Induction of 1,000+ new environment-friendly electric buses (EVs) in urban and rural routes.",
      "Free transit for students with special bus passes.",
      "Clean, modern, and GPS-tracked bus fleet with real-time tracking via TGSRTC Gamyam mobile app."
    ],
    "application_process": [
      "Board any TGSRTC Palle Velugu or Express bus.",
      "Show any valid Telangana identity proof to conductor and collect zero-fare ticket."
    ],
    "required_documents": [
      "Aadhaar Card, Voter ID, Driving License, or Residential ID"
    ]
  },
  {
    "scheme_name": "Gita Karmikula Bima (Enhanced ₹5 Lakh Life Insurance)",
    "department": "Revenue (Prohibition & Excise) and Social Welfare",
    "category": "Traditional Vocations & Occupational Life Insurance",
    "objective": "Immediate ex-gratia financial relief to surviving family members of toddy tappers in the event of accidental demise or permanent disability while tapping palm trees.",
    "eligibility_criteria": [
      "Registered toddy tapper with Toddy Tappers Cooperative Societies (TCS) or Tree for Tapping (TFT) license in Telangana.",
      "Age between 18 and 65 years."
    ],
    "benefits": [
      "₹5,00,000 (Five Lakhs) ex-gratia compensation paid directly to the nominee in case of accidental death while climbing or tapping trees.",
      "₹5,00,000 in case of permanent total disability caused by tree fall.",
      "100% premium borne by the State Government with zero burden on tappers.",
      "Direct bank credit within 7 to 10 days of accident certification."
    ],
    "application_process": [
      "TCS society registers members with Prohibition and Excise Department.",
      "Inquest and inspection report by local Excise Inspector and Tahsildar.",
      "Sanction by District Collector and electronic transfer to nominee account."
    ],
    "required_documents": [
      "Toddy Tapping License / TCS Membership Card",
      "Aadhaar Card of tapper and nominee",
      "Police FIR / Inquest Report",
      "Nominee Bank Account Passbook with IFSC"
    ]
  },
  {
    "scheme_name": "Overseas Vidya Nidhi (Ambedkar & Jyotirao Phule - Current Guidelines)",
    "department": "SC, ST, BC & Minority Welfare Departments",
    "category": "Higher Education & Global Scholarships",
    "objective": "Financial grant enabling meritorious students from SC, ST, BC, and Minority communities to pursue post-graduate and doctoral studies in top global universities abroad.",
    "eligibility_criteria": [
      "Students belonging to SC, ST, BC, and Minority communities native to Telangana.",
      "Family annual income must not exceed ₹5,00,000.",
      "Maximum age limit 35 years as of notification date.",
      "Minimum 60% marks in graduation degree.",
      "Confirmed admission in accredited universities in USA, UK, Australia, Canada, Singapore, Germany, or other designated countries with qualifying GRE/GMAT and TOEFL/IELTS scores."
    ],
    "benefits": [
      "Financial scholarship grant of up to ₹20,00,000 (Twenty Lakhs) or actual tuition fees (whichever is lower).",
      "One-way economy class international airfare ticket and visa processing fees reimbursement.",
      "Assistance for educational bank loans up to ₹10,00,000 from state financing corporations."
    ],
    "application_process": [
      "Apply online on the ePASS portal (telanganaepass.cgg.gov.in) under the Overseas Scholarship notification window.",
      "Upload university admission letter/I-20, visa, language test scores, and academic transcripts.",
      "State Level Selection Committee chaired by Principal Secretary conducts verification and awards sanction letters."
    ],
    "required_documents": [
      "Valid Passport and Visa",
      "Confirmed University Admission Offer Letter / I-20 Form",
      "TOEFL / IELTS and GRE / GMAT scorecards",
      "Degree Certificate and Consolidated Marks Memo",
      "Caste Certificate and Income Certificate from MeeSeva",
      "Nationalized Bank Account Passbook",
      "Nativity / Residence Certificate"
    ]
  },
  {
    "scheme_name": "HYDRAA (Hyderabad Disaster Response & Asset Protection Agency)",
    "department": "Municipal Administration & Urban Development (MA&UD)",
    "category": "Urban Disaster Management, Lake Conservation & Asset Protection",
    "objective": "Unified statutory enforcement authority established to safeguard lakes, water bodies, nalas, government lands, and manage urban disaster response across the Telangana Core Urban Region (TCUR).",
    "eligibility_criteria": [
      "Jurisdiction covering 2,000+ sq km across Hyderabad, Rangareddy, Medchal-Malkajgiri, and Sangareddy districts.",
      "All public water bodies, Full Tank Levels (FTL), buffer zones, and open spaces."
    ],
    "benefits": [
      "Demolition of illegal encroachments on lake beds, conservation zones, and storm water drain nalas to eliminate urban flash flooding.",
      "Dedicated 24/7 Disaster Response Force (DRF) teams equipped with modern machinery for water pumping, tree-fall clearance, and emergency rescue.",
      "Public grievance helpline for citizens to report illegal encroachments and land grabbing of public parks and lakes.",
      "Restoration of historic lakes and preservation of ecological balance in Hyderabad."
    ],
    "application_process": [
      "Citizens report encroachments or disaster emergencies to HYDRAA control room or online portal.",
      "GIS satellite imaging and revenue map verification by HYDRAA survey teams.",
      "Enforcement action and reclamation of government public assets."
    ],
    "required_documents": [
      "Grievance petition or location details with survey number / photo evidence (for citizen complaints)"
    ]
  }
]

print(f"Total current government schemes: {len(CURRENT_GOVERNMENT_SCHEMES)}")
for i, s in enumerate(CURRENT_GOVERNMENT_SCHEMES, 1):
    print(f" {i:2d}. {s['scheme_name']} [{s['category']}]")

output_files = [
    BASE_DIR / "data" / "telangana_schemes_knowledge_base.json",
    BASE_DIR / "telangana_schemes_knowledge_base.json",
    BASE_DIR / "data" / "telangana_welfare_schemes.json"
]

for p in output_files:
    with open(p, "w", encoding="utf-8") as f:
        json.dump(CURRENT_GOVERNMENT_SCHEMES, f, indent=2, ensure_ascii=False)
    print(f"Saved {len(CURRENT_GOVERNMENT_SCHEMES)} current schemes to {p}")
