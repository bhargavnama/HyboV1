#!/usr/bin/env python3
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

ADDITIONAL_SCHEMES = [
  {
    "scheme_name": "Gita Karmikula Bima",
    "department": "Revenue (Prohibition & Excise) and Social Welfare",
    "category": "Traditional Artisans & Occupational Insurance",
    "objective": "To provide financial security and immediate economic relief to families of toddy tappers (Gita Karmikulu) in the event of accidental death or permanent disability while tapping trees.",
    "eligibility_criteria": [
      "Active toddy tappers registered with Toddy Tappers Cooperative Societies (TCS) or Tree for Tapping (TFT) license holders in Telangana.",
      "Age between 18 and 65 years.",
      "Permanent resident of Telangana."
    ],
    "benefits": [
      "₹5,00,000 (Five Lakhs) direct ex-gratia insurance payout to the nominee in case of accidental death while climbing or tapping palm/toddy trees.",
      "₹5,00,000 payout in case of permanent total disability caused by tree fall.",
      "100% of the insurance premium is paid directly by the Government of Telangana.",
      "Direct bank transfer to nominee account within 7 to 10 days of accident certification."
    ],
    "application_process": [
      "TCS societies register members with the Prohibition and Excise Department.",
      "In case of mishap, local Prohibition & Excise Sub-Inspector and Revenue Inspector issue joint accident inspection report.",
      "District Collector sanctions insurance claim with electronic transfer to nominee account."
    ],
    "required_documents": [
      "Tapping License / TCS Society Membership Identity Card",
      "Aadhaar Card of the tapper and nominee",
      "Police FIR / Inquest Report (or Medical Disability Certificate)",
      "Post-Mortem Examination (PME) Report (for demise claims)",
      "Nominee Bank Account Passbook with IFSC"
    ]
  },
  {
    "scheme_name": "Telangana Micro Irrigation Project (TGMIP)",
    "department": "Agriculture & Horticulture",
    "category": "Water Conservation & Precision Agriculture",
    "objective": "To maximize water use efficiency, save agricultural electricity, and boost crop productivity through large-scale adoption of drip and sprinkler irrigation systems.",
    "eligibility_criteria": [
      "All farmers possessing agricultural land with a viable water source (borewell, open well, or canal lift) registered in Dharani.",
      "Applicable to horticulture crops, sugarcane, cotton, vegetables, oil palm, and field crops."
    ],
    "benefits": [
      "100% subsidy for SC and ST small and marginal farmers (up to 5 acres).",
      "90% subsidy for BC small and marginal farmers.",
      "80% subsidy for other general category farmers.",
      "Includes ISI-certified drip laterals, emitters, sand filters, screen filters, venturi fertilizer injectors, and 5-year free maintenance warranty."
    ],
    "application_process": [
      "Apply online through the TGMIP portal (horticulturedept.telangana.gov.in) or at District Horticulture Officer (DHO) office.",
      "MIP field engineers survey land topography and water source discharge.",
      "Administrative sanction issued, beneficiary pays nominal farmer share, and approved drip company installs equipment."
    ],
    "required_documents": [
      "Dharani Pattadar Passbook / Land Title Deed",
      "Aadhaar Card",
      "MeeSeva Caste Certificate (for SC/ST/BC subsidy)",
      "Electricity Service Connection Certificate / Borewell yield report",
      "Bank Account Details"
    ]
  },
  {
    "scheme_name": "Farm Mechanization & Custom Hiring Centres (CHC)",
    "department": "Agriculture & Farmers Welfare",
    "category": "Agricultural Mechanization & Technology",
    "objective": "To reduce labor shortages, lower cultivation costs, and increase farm productivity through subsidized tractors, harvesters, and specialized farm implements.",
    "eligibility_criteria": [
      "Individual farmers, Rythu Mithra Groups (RMGs), Farmer Producer Organizations (FPOs), and village agricultural cooperatives.",
      "Priority to small, marginal, and SC/ST farmers."
    ],
    "benefits": [
      "50% financial subsidy on tractors, power tillers, rotavators, multi-crop threshers, and laser levelers.",
      "Up to 75% subsidy for establishing village-level Custom Hiring Centres (CHCs) by SC/ST farmer groups.",
      "Concessional equipment rental rates for smallholder farmers in the village."
    ],
    "application_process": [
      "Submit application online through the Agriculture Department portal or at local Mandal Agricultural Office.",
      "AEO inspects landholding and verifies group eligibility.",
      "District Level Committee headed by District Collector sanctions subsidy voucher for authorized agricultural machinery dealer."
    ],
    "required_documents": [
      "Pattadar Passbook / Dharani Record",
      "Aadhaar Card of farmer / group members",
      "Bank Loan Sanction Letter / Quotation from authorized machinery manufacturer",
      "Group registration certificate (for CHC groups)"
    ]
  },
  {
    "scheme_name": "Rythu Vedika Platform Scheme",
    "department": "Agriculture & Farmers Welfare",
    "category": "Farmer Institutional Empowerment & Extension Centers",
    "objective": "To provide an institutional platform for farmers to assemble, organize collective bargaining, interact with agricultural scientists, access market price intelligence, and plan seasonal crop strategies.",
    "eligibility_criteria": [
      "Universal access for all farming communities, agricultural laborers, and allied sector workers in Telangana.",
      "One Rythu Vedika constructed in each of the 2,601 agricultural clusters across all 33 districts."
    ],
    "benefits": [
      "Dedicated cluster-level modern facility equipped with high-speed optical fiber internet, meeting halls, and digital screens.",
      "Permanent office for Agriculture Extension Officer (AEO) for spot soil health testing, fertilizer advice, and pest control recommendations.",
      "Direct video conferencing platform connecting farmers with scientists from PJTSAU (Prof. Jayashankar Telangana State Agricultural University).",
      "Collective marketing center and Rythu Bharosa verification desk."
    ],
    "application_process": [
      "No individual application needed. Open community civic infrastructure.",
      "Farmers participate in scheduled weekly meetings organized by cluster AEOs."
    ],
    "required_documents": [
      "Open to all farmers; Pattadar passbook or Aadhaar for availing specialized soil health card services."
    ]
  },
  {
    "scheme_name": "Palle Pragathi & Pattana Pragathi",
    "department": "Panchayat Raj & Rural Development and Municipal Administration & Urban Development",
    "category": "Rural & Urban Environmental & Civic Transformation",
    "objective": "To achieve total sanitation, expand green cover, establish scientific solid waste disposal, and create modern civic infrastructure in all gram panchayats and municipalities.",
    "eligibility_criteria": [
      "Universal civic program covering all 12,769 Gram Panchayats and 142 Urban Local Bodies (ULBs) in Telangana."
    ],
    "benefits": [
      "Construction of modern Vaikunta Dhamams (clean crematoriums/burial grounds with running water, solar lighting, and waiting sheds) in every village.",
      "Establishment of Segregation Sheds and compost yards in all villages with dedicated tractor and garbage trolley for daily door-to-door waste collection.",
      "Establishment of Palle Prakruthi Vanams (rural dense village nature parks with 2,000+ native plants and walking tracks).",
      "Regular sanitization, drain desilting, and underground electrical wiring upgrades."
    ],
    "application_process": [
      "Implemented automatically by Gram Panchayats, Municipalities, and District Collectors using state civic development funds.",
      "Citizens can report sanitation or infrastructure grievances to the Panchayat Secretary or Municipal Commissioner."
    ],
    "required_documents": [
      "Public infrastructure initiative; no individual documents required."
    ]
  },
  {
    "scheme_name": "Telangana Gurukulam Network (TSSWREIS, TTWREIS, MJPTBCWREIS & TMREIS)",
    "department": "Scheduled Castes, Scheduled Tribes, BC & Minority Welfare Departments",
    "category": "Premier Free Residential Education & Hostels",
    "objective": "To provide world-class, English-medium holistic residential education from 5th class to post-graduation for meritorious students from marginalized communities, bridging the urban-rural opportunity divide.",
    "eligibility_criteria": [
      "Students belonging to SC, ST, BC, EBC, and Minority communities.",
      "Native residents of Telangana.",
      "Family annual income under ₹1,50,000 (rural) and ₹2,00,000 (urban).",
      "Selection through state-level Common Entrance Tests (CETs)."
    ],
    "benefits": [
      "100% free English-medium education, boarding, lodging, uniforms, textbooks, bedding, and toiletries.",
      "Specialized coaching for national entrance exams: IIT-JEE, NEET, CLAT, NDA, and CA Foundation with track record of hundreds of admissions.",
      "Nutritious fine rice meals, eggs, chicken, and milk diet designed by nutritionists.",
      "Armed Forces Preparatory Schools and Law Colleges established under the network."
    ],
    "application_process": [
      "Apply online through the respective Gurukulam entrance exam portals (tswreis.ac.in, tgtwgurukulam.telangana.gov.in, mjptbcwreis.telangana.gov.in, tmreis.telangana.gov.in).",
      "Appear for state-level Gurukulam Common Entrance Test.",
      "Merit list counseling and school seat allotment based on reservation quotas."
    ],
    "required_documents": [
      "Student Aadhaar Card",
      "Caste Certificate issued by MeeSeva",
      "Income Certificate issued by MeeSeva",
      "Transfer Certificate (TC) and previous class progress report memo",
      "Passport size photographs"
    ]
  },
  {
    "scheme_name": "Chief Minister's Relief Fund (CMRF)",
    "department": "Revenue & General Administration Department (CMRF Section)",
    "category": "Emergency Medical & Critical Healthcare Assistance",
    "objective": "To provide direct non-repayable financial ex-gratia assistance to impoverished citizens facing catastrophic medical emergencies, organ transplants, or accidental crises not fully covered under insurance.",
    "eligibility_criteria": [
      "Permanent resident of Telangana belonging to low-income or BPL families.",
      "Must have undergone major surgeries, cancer therapy, kidney dialysis/transplant, heart surgeries, or ICU treatments in recognized hospitals.",
      "Patient must not have received complete coverage under any other commercial or government insurance."
    ],
    "benefits": [
      "Financial assistance ranging from ₹25,000 to ₹5,00,000 (and up to ₹10,00,000 for critical organ transplants) sanctioned directly to the patient or hospital.",
      "Cheque issued directly to the beneficiary account through District Collector or local MLA office.",
      "Covers post-operative critical medicines and ICU bed expenditure."
    ],
    "application_process": [
      "Submit detailed representation to local MLA / MP office or District Collector or online on CMRF portal (cmrf.telangana.gov.in).",
      "Scrutiny of original medical bills, discharge summary, and hospital emergency certificates by CMRF medical board.",
      "Approval by the Chief Minister's Office followed by direct electronic cheque credit."
    ],
    "required_documents": [
      "Original Hospital Discharge Summary signed by treating doctor and hospital superintendent",
      "Original detailed Hospital Pharmacy and Treatment Bills with breakdown",
      "Aadhaar Card and Food Security Card (White Ration Card)",
      "Patient / Family Head Bank Account Passbook with IFSC",
      "MLA/MP Recommendation Letter"
    ]
  },
  {
    "scheme_name": "TS-bPASS (Building Permission Approval & Self-Certification)",
    "department": "Municipal Administration & Urban Development (MA&UD)",
    "category": "Urban Governance, Building Clearances & Ease of Living",
    "objective": "To provide a transparent, single-window, hassle-free system for building permissions and layout approvals, eliminating bureaucratic corruption and delays through self-certification.",
    "eligibility_criteria": [
      "All individual plot owners, builders, and developers in GHMC, urban municipalities, and municipal corporations in Telangana.",
      "Plot must be within approved layouts or possess valid regularization (LRS)."
    ],
    "benefits": [
      "Plot size up to 75 sq yards: Zero building permission required (registration only with nominal fee of ₹1).",
      "Plot size between 75 and 500 sq yards (up to 10 meters height): Instant online approval generated immediately based on self-certification.",
      "Plots above 500 sq yards / commercial layouts: Single-window clearance guaranteed within 21 days; deemed approved if authorities do not respond within deadline.",
      "Post-verification by municipal staff with zero harassment."
    ],
    "application_process": [
      "Apply online through the TS-bPASS portal (tsbpass.telangana.gov.in).",
      "Upload property document, plan drawing, and self-declaration form.",
      "Instant building permit order generated online with QR code."
    ],
    "required_documents": [
      "Sale Deed / Registered Title Document of plot",
      "Approved Layout Copy / LRS Proceeding",
      "Building Plan Blueprint prepared by licensed architect/surveyor",
      "Aadhaar Card and Property Tax Identification Number (PTIN)"
    ]
  },
  {
    "scheme_name": "Bathukamma Saree Distribution Scheme",
    "department": "Handlooms & Textiles and Women Development",
    "category": "Cultural Empowerment & Handloom Weaver Livelihoods",
    "objective": "To support the celebration of Telangana's floral festival Bathukamma, honor adult women across the state, and guarantee year-round employment and income for local handloom/powerloom weavers.",
    "eligibility_criteria": [
      "All adult women aged 18 years and above residing in Telangana holding an active Food Security Card (White Ration Card)."
    ],
    "benefits": [
      "One brand new high-quality saree in diverse festive designs and colors gifted 100% free of cost every year before Bathukamma festival.",
      "Over 1 crore sarees distributed annually across all 33 districts.",
      "Provides steady living wages to over 15,000 powerloom and handloom weavers in Sircilla, Pochampally, and Gadwal textile clusters."
    ],
    "application_process": [
      "Distribution takes place at designated Fair Price Shops (ration shops), Gram Panchayat offices, and Municipal Ward centers.",
      "Women show their White Ration Card and Aadhaar to receive their festive saree."
    ],
    "required_documents": [
      "Food Security Card (White Ration Card)",
      "Aadhaar Card of the adult female beneficiary"
    ]
  },
  {
    "scheme_name": "Telangana Haritha Haram (TKHH)",
    "department": "Forest Department and Panchayat Raj & Rural Development",
    "category": "Afforestation, Climate Resilience & Social Forestry",
    "objective": "To increase the forest and tree cover in Telangana from 24% to 33% of the total geographical area, recharge groundwater, prevent soil erosion, and build ecological resilience.",
    "eligibility_criteria": [
      "Open to all citizens, farmers, schools, institutions, gram panchayats, and municipalities across Telangana."
    ],
    "benefits": [
      "Free distribution of high-yielding timber, shade, and fruit-bearing saplings (mango, guava, teak, neem, sandalwood, drumstick) from village nurseries.",
      "Establishment of green belts along state highways, canal bunds, and village boundaries.",
      "Monetary incentive under MGNREGS for farmers planting trees along farm bunds (tree survival incentive for 3 years).",
      "Creation of Urban Forest Parks in all major towns and cities."
    ],
    "application_process": [
      "Citizens and farmers can collect free saplings from the nearest Gram Panchayat nursery or Forest Department nursery.",
      "Institutions submit bulk sapling requisition to the District Forest Officer (DFO)."
    ],
    "required_documents": [
      "Aadhaar Card for registration in nursery distribution register."
    ]
  },
  {
    "scheme_name": "Mission Kakatiya (Lake & Minor Irrigation Tank Restoration)",
    "department": "Irrigation & Command Area Development (I&CAD)",
    "category": "Water Security & Traditional Minor Irrigation",
    "objective": "To restore, desilt, and revive the historic network of 46,531 minor irrigation tanks and chain lakes across Telangana built during the Kakatiya era, restoring groundwater and ayacut irrigation.",
    "eligibility_criteria": [
      "Farmers with agricultural lands under the ayacut of minor irrigation tanks in Telangana.",
      "Gram Panchayats and Water User Associations (WUAs)."
    ],
    "benefits": [
      "Desilting of village tanks and free carting of nutrient-rich tank silt directly onto farmers' agricultural fields, reducing synthetic fertilizer usage by 30%.",
      "Restoration of tank bunds, sluices, and weirs ensuring stable gravity irrigation for over 25 lakh acres of ayacut.",
      "Substantial recharge of groundwater aquifers and village drinking water borewells.",
      "Expansion of inland fisheries and livestock watering capacity."
    ],
    "application_process": [
      "Irrigation Department engineers execute desilting and civil works under village tank restoration packages.",
      "Farmers can lift desilted fertile silt free of charge with local revenue coordination."
    ],
    "required_documents": [
      "Public water infrastructure initiative; no individual documentation required."
    ]
  },
  {
    "scheme_name": "Assistive Devices Scheme for Persons with Disabilities",
    "department": "Women, Children, Disabled and Senior Citizens (Vikalangula Co-operative Corporation)",
    "category": "Disability Welfare & Assistive Rehabilitation",
    "objective": "To promote physical mobility, independence, and educational/vocational inclusion for persons with severe disabilities through free assistive technological aids.",
    "eligibility_criteria": [
      "Persons with 40% or more disability having a valid SADAREM Certificate.",
      "Resident of Telangana with family annual income under ₹2,00,000.",
      "Must not have received the same device within the past 3 years."
    ],
    "benefits": [
      "100% free distribution of customized battery-operated motorized tricycles, wheelchairs, and tricycles for orthopedically challenged persons.",
      "Free digital hearing aids for hearing-impaired citizens.",
      "Smart cane, Daisy players, and laptops equipped with screen-reading software for visually impaired college students.",
      "Free prosthetics, calipers, and artificial limbs."
    ],
    "application_process": [
      "Apply online through the Telangana Vikalangula Corporation portal (wdcw.telangana.gov.in) or at District Welfare Officer (DWO) office.",
      "Verification of SADAREM certificate and physical assessment camp.",
      "Sanction and distribution ceremony at district headquarters."
    ],
    "required_documents": [
      "SADAREM Disability Certificate",
      "Aadhaar Card",
      "Food Security Card (White Ration Card)",
      "Income Certificate issued by MeeSeva",
      "Recent full-length photograph showing disability"
    ]
  }
]

with open(BASE_DIR / 'data' / 'telangana_schemes_knowledge_base.json') as f:
    existing = json.load(f)

seen_names = set(s['scheme_name'].lower() for s in existing)
added_count = 0
for s in ADDITIONAL_SCHEMES:
    if s['scheme_name'].lower() not in seen_names:
        existing.append(s)
        seen_names.add(s['scheme_name'].lower())
        added_count += 1

print(f"Added {added_count} new schemes. Total now: {len(existing)}")
for idx, s in enumerate(existing, 1):
    print(f" {idx:2d}. {s['scheme_name']} ({s.get('category')})")

output_files = [
    BASE_DIR / "data" / "telangana_schemes_knowledge_base.json",
    BASE_DIR / "telangana_schemes_knowledge_base.json",
    BASE_DIR / "data" / "telangana_welfare_schemes.json"
]

for p in output_files:
    with open(p, "w", encoding="utf-8") as f:
        json.dump(existing, f, indent=2, ensure_ascii=False)
    print(f"Saved {len(existing)} schemes to {p}")
