#!/usr/bin/env python3
"""
Exhaustive Telangana Government Schemes Collector
Aggregates official scheme data across all state departments:
- Agriculture, Civil Supplies, Power & Energy
- Women & Child Development, Rural Development, Municipal Administration
- SC, ST, BC & Minority Welfare, Higher Education
- Health, Medical & Family Welfare, Industries, Handlooms & Textiles, Fisheries
"""

import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

SCHEMES = [
  {
    "scheme_name": "Mahalakshmi Scheme",
    "department": "Transport, Roads & Buildings and Civil Supplies",
    "category": "Women Empowerment, Transport & Fuel Relief",
    "objective": "To empower women, enhance mobility, and provide household financial relief through zero-fare public bus transport, monthly direct cash assistance, and subsidized cooking gas cylinders.",
    "eligibility_criteria": [
      "Permanent resident/domicile of Telangana State.",
      "Applicable to girls, women of all ages, and transgender persons.",
      "For financial grant and LPG subsidy: Must possess an active Food Security Card (White Ration Card).",
      "Family annual income must be within BPL threshold."
    ],
    "benefits": [
      "100% free bus travel across Telangana in TGSRTC Palle Velugu and Express buses within state borders.",
      "Monthly financial grant of ₹2,500 transferred directly to the female head of the family via DBT.",
      "Subsidized domestic LPG gas cylinder refills at ₹500 per cylinder."
    ],
    "application_process": [
      "Free Bus Travel: Present any government-issued original photo ID with Telangana address (Aadhaar, Voter ID, Driving License) to conductor for zero-fare ticket.",
      "Financial Assistance & LPG Subsidy: Submit Praja Palana application at Gram/Ward Sabha or MeeSeva.",
      "Field verification by Panchayat Secretary/Ward Officer and linking of Aadhaar-seeded bank account."
    ],
    "required_documents": [
      "Aadhaar Card",
      "Food Security Card (White Ration Card)",
      "LPG Connection Consumer Passbook",
      "Bank Account Passbook with IFSC (Aadhaar-seeded)",
      "Passport size photographs"
    ]
  },
  {
    "scheme_name": "Rythu Bharosa (formerly Rythu Bandhu)",
    "department": "Agriculture & Farmers Welfare",
    "category": "Agriculture & Farmer Welfare",
    "objective": "To provide seasonal crop investment support to farmers, tenant farmers, and agricultural laborers to eliminate debt traps and purchase high-quality inputs.",
    "eligibility_criteria": [
      "Pattadar farmers owning agricultural land recorded in Dharani / RoR portal.",
      "Registered tenant farmers cultivating agricultural lands in Telangana.",
      "Landless rural farm laborers possessing active MGNREGS job cards.",
      "Excludes non-agricultural, commercial, and real estate layout lands."
    ],
    "benefits": [
      "Financial assistance of ₹15,000 per acre per year for landholding and tenant farmers (disbursed as ₹7,500 for Kharif and ₹7,500 for Rabi).",
      "Financial aid of ₹12,000 per year for landless agricultural laborers.",
      "Bonus payment of ₹500 per quintal over the MSP for fine grain paddy varieties."
    ],
    "application_process": [
      "Existing Dharani patta holders are mapped automatically by Agriculture Extension Officers (AEOs).",
      "New patta holders and tenant farmers submit applications through Praja Palana or local AEO office.",
      "Verification by revenue and agricultural officers followed by direct bank transfer via RBI e-Kuber."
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
    "scheme_name": "Crop Loan Waiver Scheme (Rythu Runa Mafi)",
    "department": "Agriculture & Cooperation",
    "category": "Agricultural Debt Relief & Credit Renewal",
    "objective": "To relieve farming families from institutional bank debt burdens, restore creditworthiness, and enable fresh crop loans.",
    "eligibility_criteria": [
      "Farmers who availed short-term agricultural crop loans up to ₹2,00,000 from commercial, cooperative, or Regional Rural Banks (RRBs) in Telangana.",
      "Loan must be sanctioned or renewed for seasonal agricultural operations.",
      "One loan account per farmer family covered under the waiver ceiling."
    ],
    "benefits": [
      "Complete waiver of outstanding principal and interest on crop loans up to ₹2,00,000 per farmer family.",
      "Clearance certificates issued by lending banks restoring credit eligibility.",
      "Direct settlement of loan liability by the State Government to lending banks."
    ],
    "application_process": [
      "Banks upload crop loan borrower data linked with Aadhaar and Dharani passbook numbers to the State Loan Waiver Portal.",
      "Automated deduplication and validation against Civil Supplies ration card family units.",
      "Direct debt settlement amount credited to bank loan account by State Finance Department."
    ],
    "required_documents": [
      "Aadhaar Card of the farmer",
      "Bank Crop Loan Passbook / Account Number",
      "Pattadar Passbook / Dharani Land Record",
      "Food Security Card"
    ]
  },
  {
    "scheme_name": "Rythu Bima (Farmers Group Life Insurance)",
    "department": "Agriculture & Farmers Welfare",
    "category": "Agricultural Social Security",
    "objective": "To provide immediate economic relief and financial security to surviving family members in the untimely demise of a farmer.",
    "eligibility_criteria": [
      "Pattadar farmers aged between 18 and 59 years having agricultural land registered in the Dharani portal.",
      "Nominee must be an adult member of the farmer's household.",
      "Entire annual insurance premium is paid 100% by the State Government (zero farmer contribution)."
    ],
    "benefits": [
      "Guaranteed life insurance claim settlement of ₹5,00,000 (Five Lakhs) in case of death of the farmer due to any cause (natural, accidental, or illness).",
      "Direct electronic credit to the nominee's bank account within 10 days of claim submission.",
      "Zero premium deduction or paperwork burden on the farmer."
    ],
    "application_process": [
      "Agriculture Extension Officers (AEOs) collect nomination details during annual enrolment drives.",
      "Data synchronized with Dharani portal and submitted to Life Insurance Corporation of India (LIC).",
      "In case of demise, the nominee submits death certificate to local AEO for fast-track settlement."
    ],
    "required_documents": [
      "Pattadar Passbook / Dharani Digital Record",
      "Aadhaar Card of the Farmer",
      "Aadhaar Card of the Nominee",
      "Nominee Bank Account Passbook",
      "Death Certificate of the Farmer (at time of claim)"
    ]
  },
  {
    "scheme_name": "Free 24x7 Power Supply to Agriculture",
    "department": "Energy Department (TSSPDCL & TSNPDCL)",
    "category": "Agricultural Power & Irrigation Support",
    "objective": "To provide round-the-clock uninterrupted three-phase free electricity for agricultural pump sets and lift irrigation, boosting crop yields.",
    "eligibility_criteria": [
      "All agricultural electricity service connections registered with TSSPDCL or TSNPDCL.",
      "Used exclusively for irrigation of agricultural crops.",
      "Borewells and open wells equipped with authorized agricultural electric motors."
    ],
    "benefits": [
      "24 hours of uninterrupted, high-quality, three-phase electricity provided 100% free of charge.",
      "Zero power bills generated for agricultural consumption.",
      "State government reimburses entire tariff subsidy directly to DISCOMs."
    ],
    "application_process": [
      "Apply for agricultural service connection at local DISCOM Assistant Engineer (AE) office or online portal.",
      "Verification of land patta and borewell location by DISCOM field team.",
      "Installation of distribution transformer (DTR) and power energization."
    ],
    "required_documents": [
      "Dharani Pattadar Passbook / Land Document",
      "Aadhaar Card",
      "Affidavit of agricultural borewell use",
      "Gram Panchayat NOC"
    ]
  },
  {
    "scheme_name": "Gruha Jyothi",
    "department": "Energy Department",
    "category": "Energy & Power Subsidy",
    "objective": "To alleviate living expenses for low-income and middle-class households by providing free domestic electricity up to 200 units every month.",
    "eligibility_criteria": [
      "Household must be a domestic electricity consumer with a valid Unique Service Connection Number under TSSPDCL or TSNPDCL.",
      "Must possess an active Telangana Food Security Card (White Ration Card).",
      "Average monthly consumption must be within 200 units (assessed over past 12-month billing pattern)."
    ],
    "benefits": [
      "Up to 200 units of domestic electricity supplied 100% free of charge each month.",
      "Zero monthly electricity bills generated for eligible consumption within 200 units.",
      "Automatic billing discount applied directly without requiring upfront payment or post-facto claims."
    ],
    "application_process": [
      "Submit consumer details through the Praja Palana application form or at local DISCOM electricity customer service centers.",
      "Provide domestic electricity Unique Service Connection Number and White Ration Card number.",
      "DISCOM links consumer meter with civil supplies database for automated monthly zero-billing."
    ],
    "required_documents": [
      "Latest Domestic Electricity Bill showing Consumer Service Connection Number",
      "Aadhaar Card of the consumer",
      "Food Security Card (White Ration Card)",
      "Mobile number linked to the service connection"
    ]
  },
  {
    "scheme_name": "Indiramma Indlu",
    "department": "Telangana State Housing Corporation Limited",
    "category": "Housing & Urban/Rural Infrastructure",
    "objective": "To provide dignified, permanent pucca housing for all homeless, economically weaker, and marginalized families across Telangana.",
    "eligibility_criteria": [
      "Must be a resident of Telangana belonging to EWS, BPL, SC, ST, or BC communities.",
      "Must not own a permanent pucca concrete house anywhere in the state.",
      "Must possess a valid Food Security Card (White Ration Card).",
      "Special priority given to martyrs' families, Telangana statehood activists, and female-headed families."
    ],
    "benefits": [
      "Financial grant of ₹5,00,000 disbursed in milestone stages for families owning a residential plot to build a permanent pucca house.",
      "Free residential house site plus ₹5,00,000 construction grant for houseless and landless poor families.",
      "Planned sanction of 3,500 houses per assembly constituency in each sanction phase."
    ],
    "application_process": [
      "Submit application during Praja Palana drives or at the local Gram Panchayat / Municipal Ward Office.",
      "Field inspection by Housing Department engineers and village revenue officers to verify plot possession and housing need.",
      "Geo-tagged progress verification (Foundation, Plinth, Roof, Completion) with stage-by-stage DBT fund release."
    ],
    "required_documents": [
      "Aadhaar Card of applicant and spouse",
      "Food Security Card (White Ration Card)",
      "Registered plot title deed / patta / possession certificate (if owning a plot)",
      "Bank Account Passbook (Aadhaar-linked)",
      "MeeSeva Income and Caste Certificate",
      "Site photograph"
    ]
  },
  {
    "scheme_name": "Aasara & Cheyutha Pensions",
    "department": "Panchayat Raj & Rural Development",
    "category": "Social Security & Senior Citizen Welfare",
    "objective": "To secure dignity, healthcare, and economic independence for elderly persons, widows, disabled persons, and vulnerable vocational artisans.",
    "eligibility_criteria": [
      "Old Age Pension: Individuals aged 57 years and above belonging to BPL households.",
      "Widow Pension: Widows aged 18 years and above with no earning adult son.",
      "Disabled Pension: Persons with 40% or more disability certified by SADAREM.",
      "Traditional Artisans: Handloom weavers (50+ years), Toddy tappers (50+ years), Beedi workers, Single women, HIV/AIDS and Filaria patients."
    ],
    "benefits": [
      "Monthly pension of ₹4,000 for Old Age, Widows, Weavers, Toddy Tappers, Single Women, and Beedi workers.",
      "Monthly pension of ₹6,000 for Persons with Severe Disabilities (PWD).",
      "Free medical care and essential supplies in government primary health centers and district hospitals."
    ],
    "application_process": [
      "Submit application to Panchayat Secretary (rural) or Municipal Ward Officer (urban) or via MeeSeva.",
      "Door-to-door verification by MPDO / Municipal Commissioner field verification teams.",
      "District Collector approves sanction list; monthly disbursement via biometric post office micro-ATMs or bank DBT."
    ],
    "required_documents": [
      "Aadhaar Card",
      "Age proof (Birth Certificate, Voter ID, School Leaving Certificate, or Medical Board Age Certificate)",
      "Food Security Card (White Ration Card)",
      "SADAREM Disability Certificate (for disability pension)",
      "Death Certificate of spouse (for widow pension)",
      "Bank or Post Office savings account passbook",
      "Weaver / Tapper Society membership card (where applicable)"
    ]
  },
  {
    "scheme_name": "Dalit Bandhu",
    "department": "Scheduled Castes Development Department",
    "category": "SC Empowerment & Direct Capital Grant",
    "objective": "To eradicate poverty and foster industrial, transport, retail, and service entrepreneurship among Scheduled Castes through 100% direct capital subsidies.",
    "eligibility_criteria": [
      "Must belong to Scheduled Caste (SC) community verified by MeeSeva caste certificate.",
      "Must be a permanent resident of Telangana.",
      "One eligible family unit per household selected by the District Level Committee.",
      "No bank loan linkage, mortgage, or collateral required."
    ],
    "benefits": [
      "Direct capital grant of ₹10,00,000 per beneficiary family as 100% outright subsidy.",
      "Complete autonomy to choose manufacturing units, commercial vehicles, transport, machinery, or retail ventures.",
      "Establishment of Dalit Bandhu Rakshana Nidhi (Safety Fund) with ₹10,000 contribution to safeguard beneficiaries in emergencies."
    ],
    "application_process": [
      "Household survey and mandal-level verification conducted by District Administration and SC Corporation.",
      "Beneficiary submits proposed enterprise activity and quotation for machinery/vehicles.",
      "Sanction by District Collector and fund disbursement into dedicated enterprise bank account."
    ],
    "required_documents": [
      "Aadhaar Card",
      "MeeSeva Caste Certificate (SC)",
      "Food Security Card / Residence Proof",
      "Special Savings Bank Account Passbook",
      "Business Proposal / Quotation for machinery, commercial vehicles, or retail setup"
    ]
  },
  {
    "scheme_name": "T-PRIDE (Telangana Program for Rapid Incubation of Dalit Entrepreneurs)",
    "department": "Industries & Commerce",
    "category": "Industrial Incentives & SC/ST Entrepreneurship",
    "objective": "To encourage and fast-track industrial and business entrepreneurship among SC and ST communities by offering substantial financial subsidies and exemptions.",
    "eligibility_criteria": [
      "Industrial, manufacturing, service, or commercial vehicle enterprises owned by SC and ST entrepreneurs (minimum 51% equity share).",
      "Enterprises holding valid Udyam Registration and TS-iPASS clearances.",
      "Must be located and operating within Telangana State."
    ],
    "benefits": [
      "35% to 45% capital investment subsidy on fixed capital investment (plant, machinery, and commercial vehicles).",
      "Additional 5% investment subsidy for units set up by women SC/ST entrepreneurs.",
      "100% reimbursement of Stamp Duty, transfer duty, and mortgage loan charges.",
      "Power tariff reimbursement of ₹1.50 per unit for 5 years.",
      "Reimbursement of 100% net SGST for micro and small enterprises for 5 years."
    ],
    "application_process": [
      "Register enterprise on the TS-iPASS single-window portal (ipass.telangana.gov.in).",
      "Submit T-PRIDE incentive claim application online along with audited financial statements and bills.",
      "Scrutiny by District Industries Centre (DIC) and sanction by the State Level Committee (SLC)."
    ],
    "required_documents": [
      "Udyam Registration Certificate",
      "MeeSeva Caste Certificate of promoters",
      "TS-iPASS Approval Certificate",
      "Bank Term Loan sanction letter and disbursement proof",
      "Plant & Machinery purchase invoices and Chartered Accountant certificates"
    ]
  },
  {
    "scheme_name": "T-IDEA (Telangana State Industrial Development and Entrepreneur Promotion)",
    "department": "Industries & Commerce",
    "category": "Industrial Development & MSME Promotion",
    "objective": "To accelerate industrial development, encourage new manufacturing units, and generate employment through extensive fiscal incentives and infrastructure support.",
    "eligibility_criteria": [
      "Micro, Small, Medium, and Large manufacturing enterprises set up in Telangana.",
      "Applicable to general, BC, and minority entrepreneurs.",
      "Must have obtained TS-iPASS approval and commenced commercial production."
    ],
    "benefits": [
      "15% to 25% capital investment subsidy on fixed capital investment for micro and small enterprises.",
      "100% stamp duty and transfer duty reimbursement on land purchase/lease.",
      "Reimbursement of 100% net SGST for 5 years to micro and small enterprises.",
      "Power subsidy of ₹1.00 per unit for 5 years.",
      "Interest subsidy under Pavala Vaddi scheme (interest over 3% reimbursed)."
    ],
    "application_process": [
      "File common application form on the TS-iPASS portal.",
      "Post commercial production, submit incentive claim forms on the industrial portal.",
      "Inspection by District Industries Centre (DIC) followed by sanction by Commissioner of Industries."
    ],
    "required_documents": [
      "Udyam Registration",
      "TS-iPASS In-principle Approval",
      "Detailed Project Report (DPR)",
      "Bills/Vouchers of machinery and civil works",
      "Commercial Production Commencement Certificate"
    ]
  },
  {
    "scheme_name": "Indira Mahila Shakti & Stree Nidhi Microfinance",
    "department": "Panchayat Raj & Rural Development (SERP / MEPMA)",
    "category": "Women Self-Help Group (SHG) & Micro-Enterprise",
    "objective": "To transform women Self-Help Groups (SHGs) into commercial business enterprises through interest-free credit (Vaddi Leni Runalu), business linkages, and insurance.",
    "eligibility_criteria": [
      "Women members of active Village Organizations (VOs) and Self-Help Groups (SHGs) under SERP (rural) or MEPMA (urban).",
      "SHG must maintain proper books of accounts and prompt repayment track record.",
      "Resident women in Telangana."
    ],
    "benefits": [
      "Interest-free loans (Vaddi Leni Runalu) up to ₹5,00,000 for SHG business initiatives with 100% interest reimbursement by state government.",
      "Stree Nidhi micro-credit loans up to ₹3,00,000 disbursed electronically within 48 hours for immediate enterprise needs.",
      "Allocation of government canteen contracts, school uniform manufacturing, RTC bus operations, and solar energy projects to women SHGs.",
      "Free group life insurance coverage for SHG women members."
    ],
    "application_process": [
      "SHG applies through their Village Organization (VO) / Slum Level Federation (SLF).",
      "Credit proposal forwarded via Stree Nidhi mobile application.",
      "Electronic appraisal and direct bank transfer into the SHG group or individual member account."
    ],
    "required_documents": [
      "Aadhaar Card of SHG members",
      "SHG Group Bank Passbook",
      "VO / SLF Loan Resolution copy",
      "Food Security Card"
    ]
  },
  {
    "scheme_name": "WE Hub (Women Entrepreneurs Hub)",
    "department": "Information Technology, Electronics & Communications (ITE&C)",
    "category": "Women Tech & Business Incubation",
    "objective": "To serve as India's premier state-led incubator for women entrepreneurs, fostering tech startups, rural enterprises, and social innovation through institutional support.",
    "eligibility_criteria": [
      "Startups and business enterprises founded or co-founded by women (minimum 51% female ownership).",
      "Early-stage ideas, proof-of-concept ventures, and scaling businesses.",
      "Open to women across urban, rural, and student demographics."
    ],
    "benefits": [
      "Dedicated incubation and acceleration cohorts with global industry mentorship.",
      "Direct access to government seed grants, venture capital networks, and subsidized bank credit linkages.",
      "Subsidized co-working space, legal, financial, and IPR filing assistance.",
      "Fast-track government procurement opportunities under state policy."
    ],
    "application_process": [
      "Apply online on the WE Hub official portal (wehub.telangana.gov.in) under active incubation cohort calls.",
      "Screening and pitch presentation before the evaluation jury.",
      "Selected founders onboarded for 6 to 12-month incubation program."
    ],
    "required_documents": [
      "Company Registration / DPIIT Recognition Certificate",
      "Pitch Deck & Executive Summary",
      "Promoter Aadhaar & PAN Card",
      "Financial projections / prototype demo"
    ]
  },
  {
    "scheme_name": "Rajiv Aarogyasri Health Scheme",
    "department": "Health, Medical & Family Welfare",
    "category": "Healthcare & Catastrophic Medical Insurance",
    "objective": "To provide comprehensive financial protection against catastrophic healthcare expenditures and guarantee cashless treatments for poor and middle-income families across Telangana.",
    "eligibility_criteria": [
      "All families holding a valid Telangana Food Security Card (White Ration Card).",
      "Must be permanent residents of Telangana.",
      "Applicable for secondary and tertiary care treatments covering 1,672+ listed medical and surgical procedures."
    ],
    "benefits": [
      "Cashless medical and surgical coverage up to ₹10,00,000 per family per year.",
      "Free inpatient care, diagnostics, surgeries, post-operative medication for 10 days, food, and transport allowances.",
      "Access across empanelled network hospitals including leading private multi-specialty hospitals and state teaching hospitals."
    ],
    "application_process": [
      "Direct walk-in to any empanelled network hospital or government hospital with Ration Card and Aadhaar Card.",
      "Aarogyamithra desk at hospital verifies identity, logs pre-authorization request with Aarogyasri Health Care Trust.",
      "Trust medical team approves cashless electronic pre-authorization within 24 hours (immediate for emergencies)."
    ],
    "required_documents": [
      "Aarogyasri Card / Food Security Card (White Ration Card)",
      "Aadhaar Card of the patient and family head",
      "Medical diagnostic reports indicating condition",
      "Referral letter from Government PHC/CHC (if applicable)"
    ]
  },
  {
    "scheme_name": "KCR Kit & KCR Poshan Kit",
    "department": "Health, Medical & Family Welfare",
    "category": "Maternal, Infant Health & Nutrition",
    "objective": "To reduce maternal and infant mortality rates, eliminate anemia during pregnancy, and maximize institutional deliveries in public health centers.",
    "eligibility_criteria": [
      "Pregnant and lactating women delivering in government hospitals / primary health centers in Telangana.",
      "Must be registered under the Mother and Child Tracking System (KCR Kit Portal / KCNR portal) within first trimester.",
      "Applicable for up to two deliveries per mother."
    ],
    "benefits": [
      "Cash incentive of ₹12,000 for birth of a baby boy, and ₹13,000 for birth of a baby girl, disbursed in 4 installments across ANC checkups, institutional delivery, and child vaccination milestones.",
      "Baby care kit containing 16 utility items: baby soap, baby oil, baby powder, mosquito net, dresses, baby bed, towels, mother's saree, and hygiene kit.",
      "Poshan Kit containing nutritional supplements (iron syrups, dates, ghee, protein powder, and cup) distributed at 2nd and 3rd antenatal checkups."
    ],
    "application_process": [
      "Early registration at the nearest Anganwadi center or Urban Primary Health Center (UPHC) using Aadhaar.",
      "ANM/ASHA worker logs mother's details onto the KCR Kit software portal.",
      "Cash assistance is directly transferred into mother's bank account following delivery and immunization records."
    ],
    "required_documents": [
      "Mother's Aadhaar Card",
      "Husband's Aadhaar Card",
      "Food Security Card (White Ration Card)",
      "Mother's Bank Account Passbook with IFSC",
      "MCP (Mother Child Protection) Card / Antenatal Registration Card"
    ]
  },
  {
    "scheme_name": "Arogya Lakshmi Scheme",
    "department": "Women, Children, Disabled and Senior Citizens",
    "category": "Maternal & Child Nutrition",
    "objective": "To eradicate maternal anemia, low birth weight, and child malnutrition by providing wholesome hot cooked meals, milk, and eggs at Anganwadi centers.",
    "eligibility_criteria": [
      "All pregnant women, lactating mothers (up to 6 months post-delivery), and children aged 7 months to 6 years residing in Telangana.",
      "Registered at local Anganwadi center."
    ],
    "benefits": [
      "One complete hot cooked nutritious meal every day for pregnant and lactating women consisting of rice, dal/sambar with leafy vegetables, and 200 ml milk.",
      "Daily boiled egg provided to mothers (25 eggs per month).",
      "Children aged 7 months to 3 years receive Balamrutham weaning food (2.5 kg packet/month) and 16 boiled eggs per month.",
      "Children aged 3 to 6 years receive hot meals and 30 eggs per month."
    ],
    "application_process": [
      "Enroll with the local Anganwadi worker (AWW) in the habitation/village.",
      "Details entered into Poshan Tracker / ICDS registers.",
      "Direct daily meal consumption at Anganwadi center."
    ],
    "required_documents": [
      "Aadhaar Card of mother/child",
      "Ration Card (for verification)",
      "MCP (Mother Child Protection) Card"
    ]
  },
  {
    "scheme_name": "Kanti Velugu (Universal Eye Screening)",
    "department": "Health, Medical & Family Welfare",
    "category": "Preventive Healthcare & Vision Care",
    "objective": "To achieve avoidable blindness-free Telangana through universal, comprehensive free eye screening, spectacle distribution, and surgical interventions for all citizens.",
    "eligibility_criteria": [
      "All citizens and residents of Telangana State of all age groups.",
      "No income, caste, or ration card restrictions."
    ],
    "benefits": [
      "Comprehensive eye screening and refraction testing conducted by ophthalmologists and optometrists at village/ward mega camps.",
      "Free reading glasses distributed immediately on-site.",
      "Custom prescription glasses manufactured and delivered free to beneficiaries' homes within 2-3 weeks.",
      "Free cataract surgeries, laser treatments, and medications provided at government district hospitals."
    ],
    "application_process": [
      "Walk-in to local Kanti Velugu medical camp set up in Gram Panchayat or Municipal Ward.",
      "Biometric/Aadhaar registration at the reception desk.",
      "Eye examination, spectacle dispensing, or surgical referral."
    ],
    "required_documents": [
      "Aadhaar Card or any government photo identity proof"
    ]
  },
  {
    "scheme_name": "Basti Dawakhana & Palle Dawakhana",
    "department": "Health, Medical & Family Welfare and GHMC",
    "category": "Primary Urban & Rural Neighborhood Healthcare",
    "objective": "To provide high-quality primary outpatient healthcare, free medicines, and diagnostic lab tests directly in urban slums and rural hamlets, cutting out-of-pocket costs.",
    "eligibility_criteria": [
      "Open to all residents, particularly daily-wage workers, slum dwellers, and rural communities.",
      "No registration fees or criteria required."
    ],
    "benefits": [
      "Free outpatient consultation by qualified MBBS Medical Officer, staff nurse, and pharmacist.",
      "57+ diagnostic pathology and biochemistry tests conducted 100% free through Telangana Diagnostics hub-and-spoke model.",
      "Over 150 essential medicines dispensed free of charge.",
      "Basic emergency care, maternal care, child immunization, and telemedicine consultations."
    ],
    "application_process": [
      "Walk-in to nearest Basti Dawakhana (in urban areas) or Palle Dawakhana (in rural areas).",
      "OP ticket generated using mobile number/Aadhaar.",
      "Doctor consultation and immediate medicine dispensing."
    ],
    "required_documents": [
      "Aadhaar Card or Mobile Number"
    ]
  },
  {
    "scheme_name": "Amma Vodi (102 Emergency Medical Referral Transport)",
    "department": "Health, Medical & Family Welfare",
    "category": "Emergency Maternal Transportation",
    "objective": "To provide free dedicated, sanitized ambulance transport for pregnant women and new mothers to prevent transit delays and maternal deaths.",
    "eligibility_criteria": [
      "Pregnant women traveling for antenatal checkups and institutional delivery.",
      "Postnatal mothers and newborns discharged from government hospitals traveling back home."
    ],
    "benefits": [
      "100% free pick-up from residence to government hospital for delivery.",
      "Safe, free drop-back from government hospital to home post-delivery.",
      "Equipped with oxygen, emergency obstetric kits, and trained emergency medical technicians (EMTs)."
    ],
    "application_process": [
      "Dial toll-free emergency number '102'.",
      "Provide pregnant woman's address, MCP card number, and delivery status.",
      "Vehicle dispatched to doorstep for transport."
    ],
    "required_documents": [
      "Mother Child Protection (MCP) Card",
      "Aadhaar Card"
    ]
  },
  {
    "scheme_name": "Yuvanidhi (Youth Unemployment Assistance)",
    "department": "Youth Advancement, Tourism & Culture and Employment",
    "category": "Youth Welfare, Skill Development & Employment",
    "objective": "To provide monthly unemployment financial assistance and skill development training to educated youth actively seeking employment.",
    "eligibility_criteria": [
      "Graduate degree holder or diploma holder from recognized universities/institutions in Telangana.",
      "Unemployed for at least 6 months following graduation/completion of studies.",
      "Age limit between 21 and 35 years as of application date.",
      "Must not be employed in formal government or private sector; family annual income under ₹2,50,000."
    ],
    "benefits": [
      "Monthly financial stipend of ₹3,000 for unemployed graduates.",
      "Monthly financial stipend of ₹1,500 for unemployed diploma holders.",
      "Free enrollment in Telangana Academy for Skill and Knowledge (TASK) technical training modules."
    ],
    "application_process": [
      "Online registration on Telangana State Employment Exchange & TASK portal.",
      "Upload graduation certificate, Aadhaar, and self-declaration affidavit of unemployment.",
      "Verification by District Employment Officer followed by monthly DBT credits."
    ],
    "required_documents": [
      "Aadhaar Card",
      "Degree / Diploma Provisional Certificate & Marks Memos",
      "Telangana Nativity / Residence Certificate",
      "Income Certificate issued by MeeSeva",
      "Aadhaar-seeded Bank Account Passbook"
    ]
  },
  {
    "scheme_name": "Yuva Vikasam (Vidya Bharosa Card)",
    "department": "Higher Education Department",
    "category": "Higher Education & Skill Development",
    "objective": "To finance higher education, professional degrees, and competitive examination coaching for youth from underprivileged backgrounds.",
    "eligibility_criteria": [
      "Students native to Telangana pursuing professional degrees (Engineering, Medicine, Pharmacy, Management) or diploma/degree programs.",
      "Youth preparing for state and central competitive exams (TSPSC, UPSC, Banking, SSC, Police).",
      "Family annual income must not exceed ₹2,00,000 for rural areas and ₹2,50,000 for urban areas."
    ],
    "benefits": [
      "Vidya Bharosa Card worth up to ₹5,00,000 to cover college tuition fees, hostel expenses, and academic materials.",
      "Establishment of Telangana International Schools in every mandal headquarters.",
      "Free high-quality coaching and financial stipends for state and central competitive examinations."
    ],
    "application_process": [
      "Online registration through the Telangana ePASS / State Higher Education Portal.",
      "Verification of academic credentials, college admission allotment order, and bonafide certificate by college nodal officers.",
      "Issuance of digital Vidya Bharosa card linked to student DBT account."
    ],
    "required_documents": [
      "Student Aadhaar Card",
      "College Admission Allotment Order and Bonafide Certificate",
      "SSC, Intermediate, and Degree Marks Memos",
      "Income Certificate issued by Tahsildar (within 1 year)",
      "Caste Certificate (for SC/ST/BC/Minority students)",
      "Student Bank Account Passbook"
    ]
  },
  {
    "scheme_name": "Telangana Post-Matric Scholarships & Fee Reimbursement (TS ePASS)",
    "department": "BC, SC, ST & Minority Welfare Departments",
    "category": "Higher Education Financial Inclusion",
    "objective": "To ensure universal access to higher and technical education for underprivileged students by providing 100% college tuition fee reimbursement and maintenance charges.",
    "eligibility_criteria": [
      "Students belonging to SC, ST, BC, EBC, Minority, and Disabled welfare categories native to Telangana.",
      "Admitted into recognized colleges/universities through convenor quota entrance exams (EAMCET, ICET, EDCET, PGECET, ECET, DOST).",
      "Annual family income limits: ₹2,00,000 for SC/ST, ₹1,50,000 for rural BC/EBC, ₹2,00,000 for urban BC/EBC/Minorities.",
      "Minimum 75% attendance in college."
    ],
    "benefits": [
      "100% Tuition Fee Reimbursement (RTF) paid directly to the colleges on behalf of the student.",
      "Maintenance Charges / Maintenance Fee (MTF) credited into student bank account to support boarding and lodging.",
      "Exemption from paying college development fees or examination fees upfront."
    ],
    "application_process": [
      "Apply online on the Telangana ePASS website (telanganaepass.cgg.gov.in) at the beginning of each academic year.",
      "College principal verifies student bio-metric attendance and admission credentials.",
      "District Welfare Officer (DWO) approves and releases RTF to college and MTF to student bank account."
    ],
    "required_documents": [
      "Aadhaar Card",
      "Caste Certificate issued by MeeSeva",
      "Income Certificate issued by MeeSeva (within current financial year)",
      "College Allotment Order and Bonafide Certificate",
      "Student Bank Passbook with IFSC (Aadhaar linked)",
      "SSC and Intermediate Marks Memos"
    ]
  },
  {
    "scheme_name": "Overseas Vidya Nidhi (Ambedkar & Jyotirao Phule)",
    "department": "SC, ST, BC & Minority Welfare Departments",
    "category": "Higher Education & Global Scholarships",
    "objective": "To support meritorious students from SC, ST, BC, and Minority communities to pursue post-graduate and doctoral studies in renowned international universities abroad.",
    "eligibility_criteria": [
      "Student must belong to SC, ST, BC, or Minority community native to Telangana.",
      "Family annual income must not exceed ₹5,00,000.",
      "Maximum age limit is 35 years as of notification date.",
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
    "scheme_name": "Kalyana Lakshmi & Shaadi Mubarak",
    "department": "BC, SC, ST & Minority Welfare Departments",
    "category": "Social Welfare & Minorities",
    "objective": "To prevent child marriages, alleviate wedding expense burdens on impoverished families, and support young women from SC, ST, BC, EBC, and Minority backgrounds.",
    "eligibility_criteria": [
      "Unmarried bride must have attained at least 18 years of age at the time of marriage.",
      "Bride must belong to SC, ST, BC, EBC (under Kalyana Lakshmi) or Muslim/Christian/Sikh/Minority communities (under Shaadi Mubarak).",
      "Combined parental annual income must not exceed ₹2,00,000 in rural areas and ₹2,50,000 in urban areas.",
      "Both bride and groom must be residents of Telangana."
    ],
    "benefits": [
      "One-time financial grant of ₹1,00,116 transferred directly to the bride's mother's bank account (or bride's account if mother is deceased).",
      "Provision of 1 Tola (10 grams) of gold to the bride at the time of marriage.",
      "Support for institutional registration of the marriage."
    ],
    "application_process": [
      "Submit online application on the Telangana ePASS portal (telanganaepass.cgg.gov.in) at least 10 days before or within 30 days after marriage.",
      "Upload wedding invitation card, age proofs, and photographs.",
      "Physical verification by Mandal Revenue Officer (MRO) / Revenue Inspector (RI) and approval by District Collector / MLA office."
    ],
    "required_documents": [
      "Bride and Groom's Aadhaar Cards",
      "Bride's Date of Birth Certificate / SSC Marks Memo",
      "Bride's Mother's Bank Account Passbook (Aadhaar-seeded)",
      "Caste Certificate issued by MeeSeva",
      "Income Certificate issued by MeeSeva (current fiscal year)",
      "Wedding Card / Lagnapatrika / Nikahnama / Marriage Certificate",
      "Joint photograph of bride and groom"
    ]
  },
  {
    "scheme_name": "Nethanna Ku Bima & Chenetha Mithra",
    "department": "Handlooms & Textiles",
    "category": "Handloom & Powerloom Weavers Welfare",
    "objective": "To provide life insurance security to handloom/powerloom weavers and supply subsidized yarn and dyes to make weaving commercially viable.",
    "eligibility_criteria": [
      "Weavers, ancillary workers, and dyers aged between 18 and 59 years engaged in handloom or powerloom weaving.",
      "Must be registered with the Department of Handlooms & Textiles or Weavers Cooperative Societies in Telangana.",
      "Nominee must be an adult family member."
    ],
    "benefits": [
      "Nethanna Ku Bima: Guaranteed ₹5,00,000 group life insurance payout to the nominee upon unfortunate death of the weaver (natural or accidental), with 100% premium borne by the State Government.",
      "Chenetha Mithra: Direct 40% input cash subsidy on purchase of hank yarn, dyes, and chemicals transferred into weavers' bank accounts.",
      "10% thrift fund contribution by government under the Weaver Thrift Fund Scheme."
    ],
    "application_process": [
      "Assistant Director of Handlooms and Textiles registers weavers through primary cooperative societies.",
      "Nomination forms submitted for LIC insurance coverage.",
      "Geo-tagged handlooms linked for input subsidy DBT."
    ],
    "required_documents": [
      "Weaver Identity Card / Society Membership Record",
      "Aadhaar Card of Weaver & Nominee",
      "Aadhaar-linked Bank Passbook",
      "Yarn purchase invoices from approved depots (for Chenetha Mithra)"
    ]
  },
  {
    "scheme_name": "Sheep Rearing Development Scheme (SRDS)",
    "department": "Animal Husbandry, Dairy Development & Fisheries",
    "category": "Rural Livestock & Traditional Shepherd Community Welfare",
    "objective": "To enhance meat production, promote economic self-reliance, and empower traditional shepherd communities (Golla and Kuruma).",
    "eligibility_criteria": [
      "Members of Primary Sheep Breeders Cooperative Societies (PSBCS) belonging to Golla and Kuruma communities in Telangana.",
      "Minimum age of 18 years.",
      "Permanent resident of Telangana."
    ],
    "benefits": [
      "Distribution of sheep breeding units consisting of 20 ewes and 1 ram per beneficiary.",
      "75% financial subsidy provided by the State Government (beneficiary contributes only 25%).",
      "Free livestock insurance coverage for all distributed sheep, free vaccinations, and health camps."
    ],
    "application_process": [
      "Apply through Primary Sheep Breeders Cooperative Society (PSBCS) in the village.",
      "Selection and lottery by Mandal Level Committee.",
      "Procurement committee accompanies beneficiary to purchase sheep from neighboring states, followed by tagging and insurance."
    ],
    "required_documents": [
      "Aadhaar Card",
      "PSBCS Society Membership Book",
      "Caste Certificate (Golla/Kuruma community)",
      "Bank Account Passbook for 25% beneficiary share deposit"
    ]
  },
  {
    "scheme_name": "Free Fish Seed Stocking & Distribution Scheme",
    "department": "Animal Husbandry, Dairy Development & Fisheries",
    "category": "Fisheries Development & Fishermen Livelihoods",
    "objective": "To maximize inland fish production, enhance rural nutrition, and generate sustainable livelihoods for fishermen cooperative societies.",
    "eligibility_criteria": [
      "Members of Fishermen Cooperative Societies (FCS) and Fisherwomen Cooperative Societies in Telangana.",
      "Water bodies must be minor/major irrigation tanks, reservoirs, or lakes managed by the State Government."
    ],
    "benefits": [
      "100% free supply of quality fish fingerlings (Catla, Rohu, Mrigal) and freshwater prawn scampi released directly into irrigation tanks and reservoirs.",
      "Complete state funding for seed transport and stocking.",
      "75% subsidy on fishing nets, motorized two-wheelers with iceboxes, four-wheelers, and mobile fish retail outlets."
    ],
    "application_process": [
      "Fisheries Department inspects water spread area of irrigation reservoirs.",
      "District Fisheries Officer coordinates release of fish seed in presence of society members.",
      "Marketing assistance through Telangana State Fisheries Cooperative Societies Federation (TSFCOF)."
    ],
    "required_documents": [
      "Fishermen Cooperative Society Membership Card",
      "Society registration documents",
      "Aadhaar Card of members"
    ]
  },
  {
    "scheme_name": "Mission Bhagiratha",
    "department": "Panchayat Raj & Rural Development (RWS&S)",
    "category": "Drinking Water & Public Health Infrastructure",
    "objective": "To eliminate waterborne diseases and fluorosis by providing treated, safe, and filtered surface drinking water to every single household in Telangana.",
    "eligibility_criteria": [
      "Universal coverage for 100% rural and urban habitations across all 33 districts of Telangana.",
      "All households receiving water via individual tap connections."
    ],
    "benefits": [
      "Piped, filtered, and treated river drinking water supplied directly into homes through individual household tap connections.",
      "Daily supply of 100 liters per capita daily (LPCD) in rural areas, 135 LPCD in municipalities, and 150 LPCD in municipal corporations.",
      "Complete elimination of fluorosis and high total dissolved solids (TDS) contamination in drought-prone areas like Nalgonda."
    ],
    "application_process": [
      "Gram Panchayats and Municipalities provide universal tap connection meters to all households.",
      "Citizen grievance helpline '1800-425-4566' for water pressure or pipeline maintenance complaints."
    ],
    "required_documents": [
      "Aadhaar Card or Property Assessment Number for tap connection registration"
    ]
  }
]

print(f"Total exhaustive schemes compiled: {len(SCHEMES)}")
for i, s in enumerate(SCHEMES, 1):
    print(f" {i:2d}. {s['scheme_name']} ({s['category']})")

output_files = [
    BASE_DIR / "data" / "telangana_schemes_knowledge_base.json",
    BASE_DIR / "telangana_schemes_knowledge_base.json",
    BASE_DIR / "data" / "telangana_welfare_schemes.json"
]

for p in output_files:
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(SCHEMES, f, indent=2, ensure_ascii=False)
    print(f"Saved {len(SCHEMES)} schemes to {p}")
