# What certification changes, and what it does not

Reviewed **1 December 2026**. This is a reading of public pages, not legal advice. If a line below is not backed by a page we could open, it is marked **unverified**.

The automated check lives in `compliance/rules.json`. Edit that file to change what the studio blocks. This document is why those rules exist.

## Which clinics show a LegitScript seal

LegitScript’s own article of 17 September 2026 says a seal image can be copied or left up after certification lapses. The status of record is the checker at <https://www.legitscript.com/websites/>. The checker on that site is a form. It did not return a status sentence from this environment, so **program type and live status text are unverified for both clinics** even where a seal was seen.

| Clinic | What we could check on 1 Dec 2026 | Flag in the studio |
|---|---|---|
| **Naperville Health & Wellness Clinic** | The live footer at <https://www.napervillehwclinic.com/> contains LegitScript’s published seal code: a link to `https://www.legitscript.com/websites/?checker_keywords=napervillehwclinic.com` and an image at `https://static.legitscript.com/seals/35036201.png` titled “Verify LegitScript Approval for www.napervillehwclinic.com”. That matches the embed LegitScript tells certified sites to use. | `legitscript_certified: true`. Scope **unverified**. |
| **Irving Health & Wellness Clinic** | The studio owner says the footer on irvingwellnessclinic.com shows LegitScript. This environment could not open that site (the request returned 403, then 502), so the seal was **not** seen here. Evidence link to re-check: <https://www.legitscript.com/websites/?checker_keywords=irvingwellnessclinic.com> | `legitscript_certified: true` because the owner reported the footer. Scope **unverified**. |
| ER of Irving, ER of White Rock, ER of Lufkin | Not in the two clinic profiles this round. Their sites did not load here either. No certification was assumed. | No ready profile. The White Rock “no Botox” rule is still in the rule book for when that profile is added. |

Phone, address, services, and colors for Naperville were read on its own homepage the same day. Irving’s phone `(972) 891-8650` and the MacArthur Blvd address come from Focus Health’s public facility page and an 11 August 2026 press release, because the clinic site itself did not load. Those Irving details are secondary. The Irving colors in the profile are stand-ins, not a confirmed palette. The leaf logo is the owner’s description of the mark. The file is not in the repo.

## What LegitScript certification is

LegitScript’s Healthcare Certification standards PDF, copyright 2025 (`CHM-CE236-CR-01`), lists nine standards: licensure, legal compliance, discipline history, affiliates, disclosing where patients are served, privacy (HIPAA where it applies, plus SSL), valid prescriptions only after a licensed professional has seen the patient, transparency of claims, and advertising that follows the law and the ad platform’s rules.

LegitScript’s certification page says the program is for businesses that prescribe, sell, or take payment for prescription medication online, including telemedicine and some med spas that do that. An in-person clinic that does none of that is generally outside the program. That description is from LegitScript’s FAQ. It is not a ruling on these two clinics.

Sources:

- <https://www.legitscript.com/wp-content/uploads/2025/10/LegitScript-healthcare-certification-standards.pdf>
- <https://www.legitscript.com/certification/healthcare-certification/faq/>
- <https://www.legitscript.com/certification/certification-seal/>
- <https://www.legitscript.com/healthcare/behind-the-seal-what-the-legitscript-certification-seal-means-for-you-and-how-to-verify-its-real/>

## What Meta lets a certified advertiser do

Read on Meta’s Drugs and Pharmaceuticals standard, <https://transparency.meta.com/policies/ad-standards/restricted-goods-services/drugs-pharmaceuticals>, on 1 December 2026. The page’s policy-details dates shown in that copy were 27 February 2025 and 1 November 2024. The page text was jumbled in places. These are the sentences that came through whole:

- Online pharmacies, telehealth providers, and pharmaceutical manufacturers have to show they are licensed, or otherwise lawful, in the countries they want to target.
- They only run prescription-drug ads in countries where they are certified.
- Meta does not allow prescription-drug targeting under 18.
- Eligible countries named on the page: United States, Canada, and New Zealand.
- The advertiser has to get authorization from Meta.
- Pharmaceutical manufacturers can use that same path, or Meta’s internal review, which the page says does **not** require LegitScript.
- Promoting a prescription drug is tied to being actively certified by LegitScript **or** having passed Meta’s internal review, including a disclaimer to consult a licensed health professional or obtain a valid prescription, finishing Meta’s prescription-drug onboarding, and the country and age limits above.

The page also started a list of ads that do **not** need written authorization, and the fetch cut off after “Advertisers don’t need written authorization to run ads that:”. Third-party write-ups say the rest of that list is general telehealth services and educational ads. **That remainder is unverified here.** Do not treat it as quoted Meta text.

Meta’s older 20 July 2021 news post said it would require pre-approval for telehealth, manufacturers, and online pharmacies that promote prescription drugs. It is background, not the current standard: <https://www.facebook.com/business/news/updating-and-enforcing-facebook-ad-policies-prescription-drugs>.

The Business Help Center articles for this policy did not load (the request timed out), so anything that lives only there is **unverified**.

### How the studio uses that

A clinic marked `legitscript_certified` may name a prescription drug in the list (semaglutide, tirzepatide, Ozempic, Wegovy, Mounjaro, Zepbound, Botox) only if the ad also:

- tells people to talk with a licensed provider or that a valid prescription is required
- is targeted 18+
- is targeted only to the US, Canada, or New Zealand

A clinic that is not marked certified cannot name those drugs at all.

The profile does **not** record Meta’s separate authorization. Every drug-name ad is flagged with a reminder to confirm that authorization and the onboarding in the ad account before anyone spends. The checker cannot see the ad account.

## What still applies even with LegitScript

These are separate Meta rules. Certification does not switch them off.

**Personal attributes.** <https://transparency.meta.com/policies/ad-standards/objectionable-content/privacy-violations-personal-attributes/> (policy details date on the page: 26 June 2024). Ads must not assert or imply someone’s health, including with “you” or “your”. The page’s own examples: “Do you have diabetes?” is not allowed. “New diabetes treatment available” is allowed. “You” or “your” with no personal attribute is allowed. The studio blocks “you” or “your” next to a condition or weight, and it allows lines such as “book your consultation”.

**Health and wellness.** <https://transparency.meta.com/policies/ad-standards/restricted-goods-services/health-wellness/>. The copy retrieved on 1 December 2026 shows a policy-details date of 26 or 27 December 2024. What that text actually prohibits:

- Weight-loss, weight-gain, and cosmetic ads targeted under 18
- Statements of inferiority about appearance
- A close-up of pinching fat
- A claim that a wearable alone produces the result
- Skin whitening that permanently changes skin color
- Claims to cure, heal, or eliminate this list: diabetes, herpes, thyroid, psoriasis, Ebola, cancer, autism, Alzheimer’s, Parkinson’s, ALS, HIV. Treating symptoms is not in that ban.
- Clickbait in a health or weight context: sensational or extreme claims, or a promise of a specific outcome in a set time without a disclaimer or qualifier

What that text allows at 18+: showing a weight-loss product and its impact, and the time it took, for supplements or pills; named cosmetic procedures including injectables; and “general cosmetic” before-and-after. Prescription weight-loss products are pointed at the drugs policy.

**Not in that retrieved text:** a current ban that uses the words “before and after” for weight loss, or the phrase “unrealistic results”. Third-party changelogs say Meta removed a side-by-side weight-loss ban on 22 July 2026. **That changelog is unverified against Meta’s own change-log block**, which did not come through in the fetch. The studio still blocks before-and-after, guarantees, and dramatic pound claims as **house rules**, including because the FTC expects substantiation. Do not tell a buyer “Meta banned this sentence” unless it is in the list above.

**Body shaming.** The live health page’s phrase is “statements of inferiority” about appearance. The studio’s phrase list (stubborn fat, and similar) is a house reading of that rule.

## FTC, FDA, and testimonials

**FTC.** Health Products Compliance Guidance, the PDF retrieved for this review (<https://search.ftc.gov/system/files/ftc_gov/pdf/Health-Products-Compliance-Guidance.pdf>): ads must be truthful and substantiated before they run. A testimonial is not proof. If the person’s result is not what people generally get, the ad has to say what the typical result is, clearly. The guide’s example says “Results not typical” in fine print does not fix a dramatic before-and-after.

**Endorsement rule.** 16 CFR 255.2, <https://www.ecfr.gov/current/title-16/chapter-I/subchapter-B/part-255/section-255.2>: a consumer endorsement is read as a claim that the product does what the ad shows, and as a claim that the person’s experience is typical unless the ad clearly states what people generally achieve.

The studio fails a testimonial that has no typical-results line. “Results may vary” alone fails.

**FDA, compounded drugs.** <https://www.fda.gov/drugs/human-drug-compounding/fda-telehealth-companies-what-know-when-promoting-compounded-drugs> and <https://www.fda.gov/drugs/human-drug-compounding/compounding-and-fda-questions-and-answers>. Compounded drugs are not FDA-approved. They are not generics. The FDA tells telehealth companies not to claim a compounded drug is FDA-approved, the same as an approved drug, clinically proven to match it, or made in an FDA-approved facility. The studio blocks “FDA-approved” unless the sentence denies it, and it blocks “same as Ozempic” and the similar lines.

**“Safe”.** An unqualified “safe” next to a treatment is a house block. A specific FDA “fair balance” citation for every telehealth ad was **not** opened in this pass. **Unverified** as a Meta requirement. Do not call a drug simply “safe”.

**HIPAA.** LegitScript standard 6 says a US business that handles protected health information has to follow HIPAA. The studio’s patient-data check (record numbers, a social security pattern, a non-clinic email or phone, “patient name”) is a **house control** so chart data never lands in an ad. The regulation text itself was not re-read line by line in this pass.

**Landing page and the certified domain.** Google’s application steps say to include the certified domain. Meta’s drugs page, as retrieved, does **not** say the click must land on that exact domain. LegitScript’s nine standards do **not** say that either. The studio still requires the landing page to be on that clinic’s own site. That is a **house rule**, labeled as such in the failure message.

**Trademark use of Ozempic, Wegovy, Mounjaro, Zepbound.** Meta’s drugs page does not list a separate trademark rule in the text we retrieved. The FDA compounded-drug page is the source for blocking “same as” and “generic [brand]” lines. Naming the brand, for a certified clinic that meets the disclaimer, age, and country checks, is not blocked by itself. Confirm the clinic is actually allowed to advertise that product before you spend.

## Google Ads

Read on <https://support.google.com/adspolicy/answer/176031> (Healthcare and medicines) on 1 December 2026.

For the **United States**:

- Online pharmacies need LegitScript Healthcare Merchant Certification, or NABP Digital Pharmacy Accreditation, or NABP Healthcare Merchant Accreditation.
- Telemedicine providers need LegitScript Healthcare Merchant Certification, or NABP Healthcare Merchant Accreditation.
- The advertiser also has to be certified with Google.
- Addiction-treatment ads are a different LegitScript program. Do not assume a healthcare seal covers them.

The United States section does **not** repeat the sentence, used for the UK and for Spain, that advertisers cannot promote prescription drugs in the ad or on the landing page. A separate part of the same policy says Google restricts prescription-drug terms in ads, landing pages, and keywords, and that use “depends on location”. **Unverified:** a blanket permission to put a brand name in a Google headline. Apply for the certification that matches the business, and read the approval you actually received.

Spain’s July 2026 update (<https://support.google.com/adspolicy/answer/17219940>) allows LegitScript-certified telemedicine to promote prescription-drug **services** there, and says those advertisers cannot promote prescription drugs in the ads and landing pages. That update is about Spain, not Illinois or Texas.

Prescription-drug services overview: <https://support.google.com/adspolicy/answer/15598647>.

## House rules that are not a quote from Meta

These are in the rule book because the team asked for them. They stay on for certified and non-certified clinics.

- No before-and-after, including side by side.
- No guarantee, cure, or dramatic pound-and-timeframe line without a real typical-results sentence.
- No Focus Health ribbon, circular FH badge, or the Focus Health name on the ad. Each location uses its own logo, a transparent PNG.
- No Botox on ER of White Rock, once that profile exists.
- Hormone visuals: no ZO, no street address, no oral form, no pellets, no bioidentical claim.
- No generic stock footage. Use the clinic’s own shoot, footage they already have, or an AI shot made for the ad.
- The shared link asks for that footage and a voice before export is even offered.

## How to re-check

1. Open the four Meta pages named in `docs/POLICY-REFRESH.md`, plus the LegitScript checker links on each clinic profile.
2. If Meta’s words changed, edit `compliance/rules.json` and the matching paragraph here. Do not weaken a house rule unless the team decides to.
3. If a seal is gone, set `legitscript_certified` to false for that clinic. The strict ruleset comes back on the next check.
