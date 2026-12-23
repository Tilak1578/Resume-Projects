import json
import itertools

# ---- 1. Phrasing templates: HOW a question is asked, independent of subject ----
FORMULATION_WRAPPERS = {
    "norm_lookup": {
        "formal": "What are the applicable SEBI norms regarding {subject}?",
        "informal": "whats the rule about {subject}",
        "specific": "Under the SEBI Master Circular, what provisions govern {subject}?",
        "vague": "whats allowed for {subject}",
    },
    "procedure_lookup": {
        "formal": "What is the prescribed procedure for {subject}?",
        "informal": "how does {subject} actually work",
        "specific": "What is the step-by-step process mandated by SEBI for {subject}?",
        "vague": "how does {subject} happen",
    },
    "definition_lookup": {
        "formal": "What is the definition of {subject} as per SEBI regulations?",
        "informal": "what does {subject} mean",
        "specific": "How does SEBI define {subject} under the applicable circular?",
        "vague": "what is {subject}",
    },
    "historical": {
        "formal": "What were the SEBI norms regarding {subject} prior to the latest amendment?",
        "informal": "what used to be the rule for {subject} before it changed",
        "specific": "Under the superseded circular, what provisions governed {subject}?",
        "vague": "what was the old rule for {subject}",
    },
}

# ---- 2. Topics: WHAT a question is about, with a slot that multiplies variety ----
# document_category values match your actual document_registry.csv categories.
TOPICS = [
    # -- Scheme categorization and rationalization --
    dict(topic="scheme_classification_norms", category="scheme_categorization_rationalization",
         intent="norm_lookup", date_constraint="latest", slot="scheme_type",
         slot_values=["equity", "debt", "hybrid", "solution-oriented", "index"],
         subject="scheme classification for {scheme_type} mutual fund schemes",
         entities=["{scheme_type} scheme", "scheme classification"],
         keywords=["scheme classification", "{scheme_type}", "categorization"]),
    dict(topic="scheme_rationalization_procedure", category="scheme_categorization_rationalization",
         intent="procedure_lookup", date_constraint="latest", slot="action",
         slot_values=["merger", "consolidation", "winding-up", "conversion", "re-categorization"],
         subject="scheme {action} of mutual fund schemes",
         entities=["scheme {action}"],
         keywords=["scheme", "{action}", "rationalization"]),
    dict(topic="scheme_naming_convention", category="scheme_categorization_rationalization",
         intent="definition_lookup", date_constraint="latest", slot="cap_label",
         slot_values=["large cap", "mid cap", "small cap", "multi cap", "flexi cap"],
         subject="a {cap_label} fund under SEBI scheme categorization",
         entities=["{cap_label} fund"],
         keywords=["{cap_label}", "scheme categorization", "classification"]),
    dict(topic="old_scheme_categorization_circular", category="scheme_categorization_rationalization",
         intent="norm_lookup", date_constraint="historical", slot="scheme_type",
         slot_values=["equity", "debt", "hybrid"],
         subject="scheme categorization of {scheme_type} schemes",
         entities=["{scheme_type} scheme", "scheme categorization"],
         keywords=["scheme categorization", "{scheme_type}", "superseded"]),

    # -- NAV computation and valuation --
    dict(topic="nav_computation_methodology", category="nav_valuation",
         intent="norm_lookup", date_constraint="latest", slot="fund_type",
         slot_values=["equity fund", "debt fund", "liquid fund", "hybrid fund", "index fund"],
         subject="NAV computation methodology for {fund_type} schemes",
         entities=["NAV", "{fund_type}"],
         keywords=["NAV", "computation", "methodology", "{fund_type}"]),
    dict(topic="nav_cutoff_time", category="nav_valuation",
         intent="procedure_lookup", date_constraint="latest", slot="fund_type",
         slot_values=["liquid fund", "debt fund", "equity fund", "overnight fund", "gilt fund"],
         subject="NAV cut-off time applicability for {fund_type} subscriptions",
         entities=["{fund_type}", "NAV applicability", "cut-off time"],
         keywords=["cut-off time", "{fund_type}", "NAV applicability"]),
    dict(topic="valuation_of_securities", category="nav_valuation",
         intent="norm_lookup", date_constraint="latest", slot="asset_type",
         slot_values=["government securities", "corporate bonds", "money market instruments", "equity shares", "ETF units"],
         subject="valuation of {asset_type} held by mutual fund schemes",
         entities=["{asset_type}", "valuation"],
         keywords=["valuation", "{asset_type}", "investment norms"]),
    dict(topic="old_nav_disclosure_rules", category="nav_valuation",
         intent="norm_lookup", date_constraint="historical", slot="fund_type",
         slot_values=["equity fund", "debt fund", "liquid fund"],
         subject="NAV disclosure requirements for {fund_type} schemes",
         entities=["NAV disclosure", "{fund_type}"],
         keywords=["NAV disclosure", "{fund_type}", "superseded"]),

    # -- Investor KYC and onboarding --
    dict(topic="kyc_requirements", category="investor_protection_kyc",
         intent="norm_lookup", date_constraint="latest", slot="investor_type",
         slot_values=["resident individual", "NRI", "minor", "HUF", "institutional investor"],
         subject="KYC requirements for a {investor_type} investing in mutual funds",
         entities=["KYC", "{investor_type}"],
         keywords=["KYC", "{investor_type}", "onboarding"]),
    dict(topic="onboarding_procedure", category="investor_protection_kyc",
         intent="procedure_lookup", date_constraint="latest", slot="channel",
         slot_values=["online KYC", "in-person verification", "Aadhaar-based e-KYC", "video KYC", "offline KYC"],
         subject="investor onboarding via {channel}",
         entities=["{channel}", "investor onboarding"],
         keywords=["onboarding", "{channel}", "KYC"]),
    dict(topic="kyc_document_definition", category="investor_protection_kyc",
         intent="definition_lookup", date_constraint="latest", slot="doc_type",
         slot_values=["proof of identity", "proof of address", "PAN card", "FATCA declaration", "nomination form"],
         subject="{doc_type} in the KYC process",
         entities=["{doc_type}", "KYC"],
         keywords=["KYC", "{doc_type}", "documentation"]),
    dict(topic="old_kyc_norms", category="investor_protection_kyc",
         intent="norm_lookup", date_constraint="historical", slot="investor_type",
         slot_values=["resident individual", "NRI", "minor"],
         subject="KYC norms applicable to a {investor_type}",
         entities=["KYC", "{investor_type}"],
         keywords=["KYC", "{investor_type}", "superseded"]),

    # -- Advertisement and disclosure norms --
    dict(topic="advertisement_content_norms", category="advertisement_guidelines",
         intent="norm_lookup", date_constraint="latest", slot="ad_medium",
         slot_values=["print advertisement", "television advertisement", "digital advertisement", "social media promotion", "performance claim"],
         subject="{ad_medium} content for mutual fund schemes",
         entities=["{ad_medium}"],
         keywords=["advertisement", "{ad_medium}", "disclosure norms"]),
    dict(topic="disclosure_document_procedure", category="disclosure_sid_kim",
         intent="procedure_lookup", date_constraint="latest", slot="doc_type",
         slot_values=["Scheme Information Document", "Key Information Memorandum", "risk-o-meter", "portfolio disclosure", "expense ratio disclosure"],
         subject="preparing and publishing the {doc_type}",
         entities=["{doc_type}"],
         keywords=["disclosure", "{doc_type}", "SID", "KIM"]),
    dict(topic="riskometer_definition", category="disclosure_sid_kim",
         intent="definition_lookup", date_constraint="latest", slot="risk_level",
         slot_values=["low risk", "moderate risk", "high risk", "very high risk", "low to moderate risk"],
         subject="the \"{risk_level}\" category on the scheme risk-o-meter",
         entities=["risk-o-meter", "{risk_level}"],
         keywords=["risk-o-meter", "{risk_level}", "disclosure"]),
    dict(topic="old_advertisement_guidelines", category="advertisement_guidelines",
         intent="norm_lookup", date_constraint="historical", slot="ad_medium",
         slot_values=["print advertisement", "television advertisement", "digital advertisement"],
         subject="{ad_medium} guidelines for mutual fund schemes",
         entities=["{ad_medium}"],
         keywords=["advertisement", "{ad_medium}", "superseded"]),

    # -- Risk management and stress testing --
    dict(topic="stress_testing_requirements", category="risk_management",
         intent="norm_lookup", date_constraint="latest", slot="fund_type",
         slot_values=["debt fund", "liquid fund", "credit risk fund", "equity fund", "overnight fund"],
         subject="stress testing requirements for {fund_type} schemes",
         entities=["stress testing", "{fund_type}"],
         keywords=["stress testing", "{fund_type}", "risk management"]),
    dict(topic="risk_management_procedure", category="risk_management",
         intent="procedure_lookup", date_constraint="latest", slot="risk_type",
         slot_values=["liquidity risk", "credit risk", "market risk", "concentration risk", "interest rate risk"],
         subject="managing {risk_type} in a mutual fund portfolio",
         entities=["{risk_type}"],
         keywords=["risk management", "{risk_type}"]),
    dict(topic="risk_disclosure_definition", category="risk_management",
         intent="definition_lookup", date_constraint="latest", slot="metric",
         slot_values=["portfolio turnover ratio", "Macaulay duration", "modified duration", "standard deviation", "Value at Risk"],
         subject="{metric} as disclosed for a mutual fund scheme",
         entities=["{metric}"],
         keywords=["risk disclosure", "{metric}"]),
    dict(topic="old_stress_testing_norms", category="risk_management",
         intent="norm_lookup", date_constraint="historical", slot="fund_type",
         slot_values=["debt fund", "liquid fund", "credit risk fund"],
         subject="stress testing norms for {fund_type} schemes",
         entities=["stress testing", "{fund_type}"],
         keywords=["stress testing", "{fund_type}", "superseded"]),

    # -- Exit load, expense ratio and fee structures --
    dict(topic="exit_load_norms", category="master_circulars_regulations",
         intent="norm_lookup", date_constraint="latest", slot="scheme_type",
         slot_values=["equity fund", "debt fund", "liquid fund", "ELSS", "hybrid fund"],
         subject="exit load applicable on {scheme_type} schemes",
         entities=["exit load", "{scheme_type}"],
         keywords=["exit load", "{scheme_type}", "fee structure"]),
    dict(topic="expense_ratio_procedure", category="master_circulars_regulations",
         intent="procedure_lookup", date_constraint="latest", slot="plan_type",
         slot_values=["direct plan", "regular plan", "equity scheme", "debt scheme", "index fund"],
         subject="computing the total expense ratio for a {plan_type}",
         entities=["total expense ratio", "{plan_type}"],
         keywords=["expense ratio", "{plan_type}", "TER"]),
    dict(topic="fee_structure_definition", category="master_circulars_regulations",
         intent="definition_lookup", date_constraint="latest", slot="fee_type",
         slot_values=["exit load", "total expense ratio", "management fee", "distribution expense", "transaction charge"],
         subject="{fee_type} charged to mutual fund investors",
         entities=["{fee_type}"],
         keywords=["{fee_type}", "fee structure"]),
    dict(topic="old_exit_load_slabs", category="master_circulars_regulations",
         intent="norm_lookup", date_constraint="historical", slot="scheme_type",
         slot_values=["equity fund", "debt fund", "liquid fund"],
         subject="exit load slabs for {scheme_type} schemes",
         entities=["exit load", "{scheme_type}"],
         keywords=["exit load", "{scheme_type}", "superseded"]),
]


def fill(template_list, slot_name, slot_value):
    return [t.format(**{slot_name: slot_value}) for t in template_list]


def build_topic_examples(spec):
    wrapper_key = "historical" if spec["date_constraint"] == "historical" else spec["intent"]
    wrapper = FORMULATION_WRAPPERS[wrapper_key]
    examples = []
    for slot_value in spec["slot_values"]:
        subject = spec["subject"].format(**{spec["slot"]: slot_value})
        group_id = f"{spec['topic']}__{slot_value}".replace(" ", "_")
        label = {
            "topic": spec["topic"],
            "intent": spec["intent"],
            "entities": fill(spec["entities"], spec["slot"], slot_value),
            "authority": "SEBI",
            "document_category": spec["category"],
            "date_constraint": spec["date_constraint"],
            "keywords": fill(spec["keywords"], spec["slot"], slot_value),
        }
        for formulation, q_template in wrapper.items():
            examples.append({
                "group_id": group_id,
                "question": q_template.format(subject=subject),
                "formulation": formulation,
                "label": label,
            })
    return examples


# ---- 3. Out-of-scope and ambiguous examples (hand-written, since variety matters more than volume here) ----
OUT_OF_SCOPE_SEEDS = [
    "Which stock should I buy for quick profits this week?",
    "Which mutual fund scheme gave the highest returns in 2024?",
    "Should I invest in gold or mutual funds right now?",
    "What is the best SIP amount for a 25 year old?",
    "Will the stock market crash next month?",
    "Can you recommend a good tax-saving fund?",
    "What is the current repo rate set by RBI?",
    "How do I file my income tax return?",
    "What is cryptocurrency and should I invest in it?",
    "Which bank gives the best fixed deposit interest rate?",
]
AMBIGUOUS_SEEDS = [
    "What are the rules?",
    "Tell me about mutual funds.",
    "Is this allowed?",
    "What's the limit?",
    "How does this work?",
    "What should I know before investing?",
    "Explain the circular.",
    "What changed recently?",
]


def build_extra_examples():
    examples = []
    for i, q in enumerate(OUT_OF_SCOPE_SEEDS):
        group_id = f"oos_{i:02d}"
        label = {"topic": "out_of_scope", "intent": "out_of_scope", "entities": [],
                  "authority": "SEBI", "document_category": "n/a",
                  "date_constraint": "latest", "keywords": []}
        for formulation, q_text in [("formal", q), ("informal", q.lower().rstrip("?") + "?")]:
            examples.append({"group_id": group_id, "question": q_text,
                              "formulation": formulation, "label": label})
    for i, q in enumerate(AMBIGUOUS_SEEDS):
        group_id = f"ambig_{i:02d}"
        label = {"topic": "ambiguous", "intent": "out_of_scope", "entities": [],
                  "authority": "SEBI", "document_category": "n/a",
                  "date_constraint": "latest", "keywords": []}
        for formulation, q_text in [("vague", q), ("informal", q.lower())]:
            examples.append({"group_id": group_id, "question": q_text,
                              "formulation": formulation, "label": label})
    return examples


if __name__ == "__main__":
    all_examples = []
    for spec in TOPICS:
        all_examples.extend(build_topic_examples(spec))
    all_examples.extend(build_extra_examples())

    groups = {ex["group_id"] for ex in all_examples}
    print(f"Generated {len(all_examples)} examples across {len(groups)} paraphrase groups "
          f"({len(TOPICS)} templated topics + out-of-scope/ambiguous).")

    with open("data/processed/finetune_dataset.jsonl", "w", encoding="utf-8") as f:
        for ex in all_examples:
            f.write(json.dumps(ex) + "\n")
    print("Saved to data/processed/finetune_dataset.jsonl")