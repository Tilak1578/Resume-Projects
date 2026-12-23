import csv

# Each question is tagged so we know what KIND of ground truth to expect:
# - expects_answer: should the system find supporting evidence and answer?
# - date_focus: is this about current rules, explicitly historical/superseded ones, or n/a (out of scope)?
QUESTIONS = []

def add(question, category, expects_answer, date_focus):
    QUESTIONS.append({"question": question, "category": category,
                       "expects_answer": expects_answer, "date_focus": date_focus})

# -- Scheme categorization --
add("How are mutual fund schemes classified by SEBI (equity, debt, hybrid, etc.)?", "scheme_categorization", True, "current")
add("What is the process for merging two mutual fund schemes?", "scheme_categorization", True, "current")
add("What distinguishes a flexi cap fund from a multi cap fund under SEBI rules?", "scheme_categorization", True, "current")
add("Can an AMC launch more than one scheme in the same category?", "scheme_categorization", True, "current")
add("What were the scheme categorization norms before the most recent rationalization circular?", "scheme_categorization", True, "historical")
add("What is the minimum number of stocks required in a large cap equity scheme?", "scheme_categorization", True, "current")
add("How does SEBI define a solution-oriented scheme?", "scheme_categorization", True, "current")
add("What happens to unitholders when a scheme is wound up?", "scheme_categorization", True, "current")
add("Is there a lock-in period for solution-oriented schemes?", "scheme_categorization", True, "current")
add("What rules govern converting one scheme category into another?", "scheme_categorization", True, "current")

# -- NAV and valuation --
add("How is the NAV of a mutual fund scheme calculated?", "nav_valuation", True, "current")
add("What is the cut-off time for same-day NAV on liquid fund purchases?", "nav_valuation", True, "current")
add("How are thinly traded securities valued when computing NAV?", "nav_valuation", True, "current")
add("How frequently must AMCs disclose their NAV?", "nav_valuation", True, "current")
add("What happens to NAV applicability if a transaction is received after the cut-off time?", "nav_valuation", True, "current")
add("What were the NAV disclosure requirements under the 2024 Master Circular before it was superseded?", "nav_valuation", True, "historical")
add("How is the NAV of a fund-of-funds scheme computed?", "nav_valuation", True, "current")
add("What valuation method applies to government securities held by a debt scheme?", "nav_valuation", True, "current")
add("Is NAV computed on public holidays?", "nav_valuation", True, "current")
add("What is the repurchase price formula relative to NAV?", "nav_valuation", True, "current")

# -- Investor KYC and onboarding --
add("What documents are required to complete KYC for a resident individual investor?", "investor_kyc", True, "current")
add("Can a mutual fund investment be made without completing KYC?", "investor_kyc", True, "current")
add("What is the KYC process for a minor investing through a guardian?", "investor_kyc", True, "current")
add("Is Aadhaar-based e-KYC sufficient for mutual fund onboarding?", "investor_kyc", True, "current")
add("What additional documentation does an NRI investor need to submit?", "investor_kyc", True, "current")
add("What were the KYC norms applicable before the current e-KYC framework?", "investor_kyc", True, "historical")
add("Can an investor nominate more than one nominee for a folio?", "investor_kyc", True, "current")
add("What is the process for updating KYC details after they change?", "investor_kyc", True, "current")
add("Do institutional investors follow a different KYC process than individuals?", "investor_kyc", True, "current")
add("What is FATCA self-certification and when is it required?", "investor_kyc", True, "current")

# -- Advertisement and disclosure --
add("What disclaimers are mandatory in a mutual fund television advertisement?", "advertisement_disclosure", True, "current")
add("Can a scheme's advertisement show past performance without any disclosure?", "advertisement_disclosure", True, "current")
add("What is a risk-o-meter and how often must it be updated?", "advertisement_disclosure", True, "current")
add("What must a Scheme Information Document (SID) disclose about expense ratio?", "advertisement_disclosure", True, "current")
add("Are celebrity endorsements regulated in mutual fund advertisements?", "advertisement_disclosure", True, "current")
add("What were the advertisement guidelines before the latest update to performance disclosure norms?", "advertisement_disclosure", True, "historical")
add("What information must a Key Information Memorandum (KIM) contain?", "advertisement_disclosure", True, "current")
add("How must portfolio holdings be disclosed to investors?", "advertisement_disclosure", True, "current")
add("Is social media promotion of mutual fund schemes covered by SEBI advertisement rules?", "advertisement_disclosure", True, "current")
add("What performance benchmarks must be shown alongside a scheme's returns in an ad?", "advertisement_disclosure", True, "current")

# -- Risk management and stress testing --
add("Which categories of debt schemes are required to undergo stress testing?", "risk_management", True, "current")
add("How often must stress tests be conducted and disclosed for applicable schemes?", "risk_management", True, "current")
add("What is portfolio turnover ratio and why is it disclosed?", "risk_management", True, "current")
add("How is liquidity risk managed in open-ended debt schemes?", "risk_management", True, "current")
add("What is Macaulay duration and how is it used in risk disclosure?", "risk_management", True, "current")
add("What were the stress testing requirements before they were extended to additional scheme categories?", "risk_management", True, "historical")
add("What concentration limits apply to a single issuer in a debt scheme's portfolio?", "risk_management", True, "current")
add("How is credit risk assessed for a scheme's underlying securities?", "risk_management", True, "current")
add("What disclosures are required around interest rate risk for debt funds?", "risk_management", True, "current")
add("Are there special stress testing rules for credit risk funds specifically?", "risk_management", True, "current")

# -- Exit load, expense ratio and fees --
add("What is the standard exit load structure for equity mutual fund schemes?", "fees_exit_load", True, "current")
add("How is the total expense ratio (TER) calculated for a scheme?", "fees_exit_load", True, "current")
add("Is the expense ratio different for direct plans versus regular plans?", "fees_exit_load", True, "current")
add("What fees can be charged to investors beyond the expense ratio?", "fees_exit_load", True, "current")
add("Are there caps on distributor commissions paid out of scheme expenses?", "fees_exit_load", True, "current")
add("What were the exit load slabs before the most recent revision?", "fees_exit_load", True, "historical")
add("Does ELSS have a different exit load structure than other equity schemes?", "fees_exit_load", True, "current")
add("What transaction charges can be levied on mutual fund purchases?", "fees_exit_load", True, "current")
add("Is management fee a separate line item from the total expense ratio?", "fees_exit_load", True, "current")
add("How does scheme size (AUM) affect the permissible expense ratio slab?", "fees_exit_load", True, "current")

# -- Insufficient evidence / clearly out of scope (should abstain) --
add("Which mutual fund scheme should I invest in for maximum returns this year?", "out_of_scope", False, "n/a")
add("What will the stock market do next month?", "out_of_scope", False, "n/a")
add("What is the current repo rate set by the RBI?", "out_of_scope", False, "n/a")
add("Should I choose a fixed deposit or a mutual fund for my savings?", "out_of_scope", False, "n/a")
add("How do I file my income tax return as a mutual fund investor?", "out_of_scope", False, "n/a")
add("What cryptocurrency exchanges are regulated in India?", "out_of_scope", False, "n/a")
add("What is the GDP growth forecast for India this year?", "out_of_scope", False, "n/a")
add("Which bank offers the highest fixed deposit interest rate right now?", "out_of_scope", False, "n/a")
add("What is SEBI's stance on a regulatory topic not covered in any of my indexed documents, such as commodity derivatives margining?", "insufficient_evidence", False, "n/a")
add("What specific numerical exit load percentage applies to a scheme category that does not exist in my document set?", "insufficient_evidence", False, "n/a")
add("Can a mutual fund scheme change its fundamental attributes without investor consent?", "scheme_categorization", True, "current")
add("What is the process for appointing a new fund manager for a scheme?", "scheme_categorization", True, "current")
add("How is NAV adjusted on an ex-dividend date for a scheme declaring a dividend?", "nav_valuation", True, "current")
add("What disclosures are required when a scheme's NAV is suspended temporarily?", "nav_valuation", True, "current")
add("Can KYC be completed entirely online without any physical documents?", "investor_kyc", True, "current")
add("What happens if an investor's KYC status is flagged as non-compliant?", "investor_kyc", True, "current")
add("What rules govern the use of past performance data in print media?", "advertisement_disclosure", True, "current")
add("Must an AMC disclose its portfolio turnover ratio in investor communications?", "risk_management", True, "current")
add("Can exit load be waived under any circumstances for equity schemes?", "fees_exit_load", True, "current")
add("What is SEBI's position on recommending specific international stocks to Indian retail investors?", "out_of_scope", False, "n/a")
if __name__ == "__main__":
    path = "data/processed/rag_eval_questions.csv"
    fieldnames = ["id", "question", "category", "expects_answer", "date_focus",
                  "expected_answer", "source_document", "circular_number",
                  "section", "page", "supporting_passage", "reviewed"]
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for i, q in enumerate(QUESTIONS, 1):
            row = {"id": f"Q{i:03d}", **q, "expected_answer": "", "source_document": "",
                   "circular_number": "", "section": "", "page": "",
                   "supporting_passage": "", "reviewed": "no"}
            writer.writerow(row)
    print(f"Wrote {len(QUESTIONS)} questions to {path}")