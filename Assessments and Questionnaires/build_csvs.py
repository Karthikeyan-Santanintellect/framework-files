"""Build the Assessments & Questionnaires node and relationship CSVs.

Extracts the three assessment question banks that ship inside the DTOP-OLD
client and server into the same `nodes_<Label>.csv` / `rels_<TYPE>.csv` shape
used by the other folders in this repository:

  1. HIPAA Security Risk Assessment (SRA): sraFullData.json (canonical, read by
     RiskQuestionnairePage.tsx), with sraQuestionsData.json (older) and
     sraVulnerabilitiesData.json (stub) kept as superseded DataSources.
  2. Expert Questionnaire: cprm_statements.json, the bank that
     client/src/lib/expert-statements.ts loads. ExpertQuestionnaireTab.tsx
     answers every statement in it (`criStatements = allStatements`), across
     9 frameworks. cri_statements.json, its CRI-only subset, is no longer
     imported and is kept as a superseded DataSource.
  3. Maturity Assessment: the 9 statement banks the 9 maturityAssessment domain
     agents attach (one per agent, read from each agent's constant.py).

    python "Assessments and Questionnaires/build_csvs.py"

Design decisions:

* SRA question ids are section-scoped (`Q1` recurs in every section), so
  every question is keyed by (section, id) and each option's `next` branch is
  resolved within its own section.
* A maturity statement id can appear in several domain banks, worded for that
  domain's team. Statements are keyed by (domain, statement id), which is
  unique within each bank.
* "All Mapped DTOM Domains" is stored as the `mapped_domains` property. It is
  exactly the set of banks (plus GOV-Govern.md) that hold the same id, so it
  adds no edge that HAS_STATEMENT plus a shared statement_id does not already
  give; no MAPPED_TO_DOMAIN edge is emitted.
* The banks carry no subject tags any more (Summary.md says so; Tag-Mapping.md
  maps tag -> domain, not statement -> tag), so there is no SubjectTag label.
* Subcategory paths are framework-specific (the same path text occurs under
  CRA and CRI with different meanings), so a Subcategory is keyed by
  (framework, path) and shared by Expert and Maturity statements.
* ALSO_IN links each Expert statement to every maturity statement sharing its
  statement id.

Everything written is present in the source files; the only derived values are
counts and deterministic ids.
"""

from __future__ import annotations

import csv
import hashlib
import json
import re
from pathlib import Path

DTOP = Path("/Users/gauthamsmacbook/Apps/Santan/DTOP-OLD")
DATA_REL = "client/src/data"
DATA = DTOP / DATA_REL
AGENTS_REL = "server/services/agents"
MAT_REL = f"{AGENTS_REL}/domains/assessments/maturityAssessment"
STMT_REL = f"{AGENTS_REL}/domains/assessments/llmAssessment/statments"
OUT = Path(__file__).resolve().parent

MATURITY_ROUTE = "/dtop/api/v3/maturity-assessment"

# Maturity domains in the order maturityAssessment/app.py's DOMAIN_CODES runs
# them: (code, agent folder, readable name from app.py's DOMAIN_NAMES).
# The bank each agent attaches is read from its constant.py below, not assumed.
MATURITY = [
    ("IAM", "IdentityProvider", "Identity and Access Management"),
    ("INS", "NetworkSecurity", "Infrastructure and Network Security"),
    ("APS", "ApplicationSecurity", "Application and Product Security"),
    ("CPS", "CloudSecurityPosture", "Cloud and Platform Security"),
    ("CDR", "CyberDefenceResilience", "Cyber Defence and Resilience"),
    ("DPP", "DataGovernanceAndPrivacy", "Data Privacy, Protection and Governance"),
    ("TPR", "ThirdPartyRisk", "Third-Party or Supply Chain Risk"),
    ("PPS", "HumanResources", "Personnel & Physical Security"),
    ("AIS", "AiSecurity", "AI Safety & Security"),
]

# From client/src/lib/expert-statements.ts: FRAMEWORK_LABELS, DOMAIN_FULL_NAMES,
# DOMAIN_ORDER and COMBINED_FRAMEWORK_LABEL.
EXPERT_FRAMEWORK_LABELS = {
    "cri": "CRI Profile v2.2",
    "privacy": "NIST Privacy Framework",
    "cra": "CRA Profile",
    "csa": "CSA Profile",
    "csa_master": "CSA Master Framework Taxonomy",
    "cis": "CIS Profile",
    "mitre_safe_ai": "MITRE SAFE-AI",
    "owasp_ai_exchange": "OWASP AI Exchange",
    "nist_ai_rmf": "NIST AI RMF 1.0",
}
EXPERT_DOMAIN_NAMES = {
    "IAM": "Identity and Access Management",
    "INS": "Infrastructure and Network Security",
    "APS": "Application Security (Secure SDLC)",
    "CPS": "Cloud and Platform Security",
    "CDR": "Cyber Defence and Resilience",
    "DPP": "Data Privacy, Protection and Governance",
    "TPR": "Third-Party or Supply Chain Risk Management",
    "PPS": "Personnel & Physical Security",
    "AIS": "AI Safety & Security",
    "GEN": "Governance & Enterprise Risk (Domain-Agnostic)",
}
EXPERT_DOMAIN_ORDER = ["IAM", "INS", "APS", "CPS", "CDR", "DPP", "TPR", "PPS", "AIS", "GEN"]
COMBINED_FRAMEWORK_LABEL = ("CRI Profile v2.2 + NIST Privacy Framework + "
                            "CRA, CSA, CIS and AI framework DTOM mappings")

STMT_HEADER = ["Statement Id", "Framework", "Function / Category / Subcategory",
               "Diagnostic Statement", "All Mapped DTOM Domains"]


def h(text: str) -> str:
    return hashlib.md5(text.encode("utf-8")).hexdigest()[:10]


def slug(text: str) -> str:
    s = re.sub(r"[^A-Za-z0-9]+", "_", text).strip("_").lower()
    return re.sub(r"_+", "_", s)


def write(filename: str, header: list[str], rows: list[list]) -> None:
    with (OUT / filename).open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, quoting=csv.QUOTE_MINIMAL)
        w.writerow(header)
        w.writerows(rows)
    print(f"  {filename:<34} {len(rows):>5} rows")


def attached_bank(agent: str) -> str:
    """The single statement bank an agent's constant.py attaches."""
    text = (DTOP / MAT_REL / agent / "constant.py").read_text(encoding="utf-8")
    found = re.findall(r"domains/assessments/llmAssessment/statments/([^'\"]+\.md)", text)
    if len(found) != 1:
        raise SystemExit(f"{agent}/constant.py attaches {found!r}, expected one .md")
    return found[0]


def read_bank(filename: str, code: str, name: str) -> list[dict]:
    """Rows of one maturity bank in the 5-column CPRM table format."""
    lines = (DTOP / STMT_REL / filename).read_text(encoding="utf-8").splitlines()
    if lines[0].strip() != f"# {code} — {name}":
        raise SystemExit(f"{filename}: heading {lines[0]!r} does not match {code} — {name}")
    table = [l for l in lines if l.startswith("|")]
    header = [c.strip() for c in table[0].strip()[1:-1].split("|")]
    if header != STMT_HEADER:
        raise SystemExit(f"{filename}: unexpected header {header!r}")
    rows = []
    for l in table[2:]:
        cells = [c.strip() for c in l.strip()[1:-1].split("|")]
        if len(cells) != 5:
            raise SystemExit(f"{filename}: row has {len(cells)} cells: {l[:80]}")
        sid, fw, path, stmt, mapped = cells
        prefix = f"{sid}: "
        if not stmt.startswith(prefix):
            raise SystemExit(f"{filename}: statement does not start with '{prefix}'")
        rows.append({"statement_id": sid, "framework": fw, "subcategory": path,
                     "description": stmt[len(prefix):].strip(), "mapped": mapped})
    trailer = [l for l in lines if re.fullmatch(r"\*\d+ rows\*", l.strip())]
    if trailer and int(re.search(r"\d+", trailer[-1]).group()) != len(rows):
        raise SystemExit(f"{filename}: {len(rows)} rows parsed, trailer says {trailer[-1]}")
    return rows


# collectors -----------------------------------------------------------------
subcats: dict[tuple[str, str], str] = {}   # (framework, path) -> id
threats: dict[str, str] = {}               # text -> id


def subcat_id(framework: str, path: str) -> str:
    key = (framework, path.strip())
    if key not in subcats:
        subcats[key] = f"sub_{h(framework + chr(31) + key[1])}"
    return subcats[key]


def threat_id(text: str) -> str:
    text = text.strip()
    if text not in threats:
        threats[text] = f"thr_{h(text)}"
    return threats[text]


def main() -> None:
    SRC = "DTOP-OLD"  # short provenance prefix used in source_document

    n_asmt, n_ds, n_sec, n_q, n_opt = [], [], [], [], []
    n_vuln, n_stmt, n_dom, n_sup = [], [], [], []
    r_has_section, r_has_question, r_has_option, r_leads_to = [], [], [], []
    r_has_vuln, r_has_threat, r_cites = [], [], []
    r_has_domain, r_has_statement, r_in_sub, r_also_in = [], [], [], []
    r_sourced, r_supersedes, r_prior, r_from_src = [], [], [], []

    # -- DataSource nodes ------------------------------------------------
    def ds(sid, path, kind, note=""):
        if not (DTOP / path).is_file():
            raise SystemExit(f"DataSource path does not exist in DTOP-OLD: {path}")
        n_ds.append([sid, path, kind, note, path])
        return sid

    # =========================== SRA ====================================
    full = json.loads((DATA / "sraFullData.json").read_text())["sections"]
    old = json.loads((DATA / "sraQuestionsData.json").read_text())["sections"]
    stub = json.loads((DATA / "sraVulnerabilitiesData.json").read_text())
    old_text = {(s["id"], q["id"]): q["text"] for s in old for q in s["questions"]}
    n_old_q = sum(len(s["questions"]) for s in old)

    sra_full = ds("src_srafulldata", f"{DATA_REL}/sraFullData.json", "json",
                  "Canonical HIPAA SRA question and vulnerability bank, "
                  "imported by RiskQuestionnairePage.tsx")
    sra_old = ds("src_sraquestionsdata", f"{DATA_REL}/sraQuestionsData.json", "json",
                 f"Older SRA question set ({n_old_q}q, no education/reference); "
                 "superseded, not imported")
    sra_stub = ds("src_sravulnerabilitiesdata", f"{DATA_REL}/sraVulnerabilitiesData.json",
                  "json", f"{len(stub)}-group vulnerability stub; superseded by "
                  "sraFullData, not imported")

    n_asmt.append(["asmt_sra", "HIPAA Security Risk Assessment (SRA)",
                   "HIPAA Security Rule", "branching",
                   sum(len(s["questions"]) for s in full),
                   sum(len(s.get("vulnerabilities", [])) for s in full),
                   "SraPage.tsx, RiskQuestionnairePage.tsx",
                   "/risk-intelligence/security-risk-assessment, "
                   "/risk-intelligence/risk-questionnaire",
                   "Client routes take an optional /:roleSlug prefix. The legacy /sra, "
                   "/sra/questions and /sra/questionnaire routes redirect to these.",
                   SRC])
    r_sourced += [["asmt_sra", sra_full, "SOURCED_FROM", SRC]]
    r_supersedes += [[sra_full, sra_old, "SUPERSEDES", SRC],
                     [sra_full, sra_stub, "SUPERSEDES", SRC]]

    for s in full:
        secn = re.search(r"\d+", s["id"]).group()
        sec_id = f"sra_s{secn}"
        n_sec.append([sec_id, s["title"], s["id"], s["title"],
                      len(s["questions"]), len(s.get("vulnerabilities", [])), SRC])
        r_has_section.append(["asmt_sra", sec_id, "HAS_SECTION", SRC])

        for q in s["questions"]:
            qid = f"{sec_id}_{slug(q['id'])}"
            n_q.append([qid, q["id"], sec_id, q["text"], len(q["options"]), SRC])
            r_has_question.append([sec_id, qid, "HAS_QUESTION", SRC])

            # superseded prior text
            prev = old_text.get((s["id"], q["id"]))
            if prev is not None and prev != q["text"]:
                sup_id = f"sup_{sec_id}_{slug(q['id'])}"
                n_sup.append([sup_id, q["id"], sec_id, prev, SRC])
                r_prior.append([qid, sup_id, "HAD_PRIOR_TEXT", SRC])
                r_from_src.append([sup_id, sra_old, "FROM_SOURCE", SRC])

            for i, o in enumerate(q["options"], 1):
                oid = f"{qid}_o{i}"
                n_opt.append([oid, qid, i, o.get("text", ""),
                              o.get("education", ""), o.get("reference", ""),
                              o.get("next", ""), SRC])
                r_has_option.append([qid, oid, "HAS_OPTION", SRC])
                nx = o.get("next")
                if nx and nx != "END":
                    tgt = f"{sec_id}_{slug(nx)}"
                    r_leads_to.append([oid, tgt, "LEADS_TO", nx, SRC])
                # references: one line per framework -> CITES edge with detail
                for line in re.split(r"[\n;]", o.get("reference", "")):
                    m = re.match(r"\s*(HIPAA|NIST CSF|HPH CPG|HICP)\s*:\s*(.*)$",
                                 line.strip())
                    if m:
                        r_cites.append([oid, f"fw_{slug(m.group(1))}", "CITES",
                                        m.group(2).strip(), SRC])

        for v in s.get("vulnerabilities", []):
            vid = f"{sec_id}_{slug(v['id'])}"
            n_vuln.append([vid, v["id"], sec_id, v["title"],
                           len(v.get("threats", [])), SRC])
            r_has_vuln.append([sec_id, vid, "HAS_VULNERABILITY", SRC])
            for t in v.get("threats", []):
                r_has_threat.append([vid, threat_id(t), "HAS_THREAT", SRC])

    # ======================== Expert ====================================
    cprm = json.loads((DATA / "cprm_statements.json").read_text())
    cri = json.loads((DATA / "cri_statements.json").read_text())
    exp_fws = sorted({x["framework"] for x in cprm},
                     key=list(EXPERT_FRAMEWORK_LABELS).index)
    cprm_src = ds("src_cprm_statements", f"{DATA_REL}/cprm_statements.json", "json",
                  f"Expert Questionnaire bank loaded by client/src/lib/expert-statements.ts: "
                  f"{len(cprm)} statements across {len(exp_fws)} frameworks")
    cri_src = ds("src_cri_statements", f"{DATA_REL}/cri_statements.json", "json",
                 f"CRI Profile v2.2 subset ({len(cri)} statements) of cprm_statements.json; "
                 "superseded, not imported")
    r_supersedes.append([cprm_src, cri_src, "SUPERSEDES", SRC])

    n_asmt.append(["asmt_expert", "Expert Questionnaire",
                   COMBINED_FRAMEWORK_LABEL, "diagnostic", len(cprm), 0,
                   "ExpertQuestionnaireTab.tsx, MaturityAssessmentPage.tsx",
                   "/governance/security-maturity",
                   "Every statement in cprm_statements.json is answered "
                   "(ExpertQuestionnaireTab.tsx sets criStatements = allStatements). "
                   "Frameworks: " + ", ".join(EXPERT_FRAMEWORK_LABELS[f] for f in exp_fws)
                   + ". The legacy /management/maturity-assessment route redirects here.",
                   SRC])
    r_sourced.append(["asmt_expert", cprm_src, "SOURCED_FROM", SRC])

    exp_counts: dict[str, int] = {}
    for x in cprm:
        exp_counts[x["category"]] = exp_counts.get(x["category"], 0) + 1
    unknown = set(exp_counts) - set(EXPERT_DOMAIN_ORDER)
    if unknown:
        raise SystemExit(f"cprm_statements.json has unknown categories {unknown}")
    for code in EXPERT_DOMAIN_ORDER:
        if code not in exp_counts:
            continue
        dom_id = f"dom_exp_{slug(code)}"
        n_dom.append([dom_id, EXPERT_DOMAIN_NAMES[code], code, "expert",
                      exp_counts[code], "", "", f"{DATA_REL}/cprm_statements.json", SRC])
        r_has_domain.append(["asmt_expert", dom_id, "HAS_DOMAIN", SRC])

    exp_stmt_ids: list[tuple[str, str]] = []   # (node_id, statement_id)
    seen: set[str] = set()
    for x in cprm:
        sid = f"stmt_exp_{slug(x['statement_id'])}"
        if sid in seen:
            raise SystemExit(f"duplicate expert statement key {sid}")
        seen.add(sid)
        fw = EXPERT_FRAMEWORK_LABELS[x["framework"]]
        n_stmt.append([sid, "expert", x["statement_id"], x["description"],
                       x["subcategory"], fw, x["category"],
                       ", ".join(x.get("domains", [])), x.get("function", ""),
                       " | ".join(x.get("options") or []),
                       x.get("recommended_option", ""), SRC])
        r_has_statement.append([f"dom_exp_{slug(x['category'])}", sid,
                                "HAS_STATEMENT", SRC])
        if x["subcategory"].strip():
            r_in_sub.append([sid, subcat_id(fw, x["subcategory"]), "IN_SUBCATEGORY", SRC])
        exp_stmt_ids.append((sid, x["statement_id"]))

    # ======================== Maturity ==================================
    mat_rows: dict[str, list[dict]] = {}
    mat_files: dict[str, str] = {}
    for code, agent, name in MATURITY:
        mat_files[code] = attached_bank(agent)
        mat_rows[code] = read_bank(mat_files[code], code, name)
    mat_fw_counts: dict[str, int] = {}
    for rows in mat_rows.values():
        for r in rows:
            mat_fw_counts[r["framework"]] = mat_fw_counts.get(r["framework"], 0) + 1
    # CRI first (as the UI labels it), then the others by statement count
    mat_fws = sorted(mat_fw_counts, key=lambda f: (f != "CRI Profile v2.2", -mat_fw_counts[f]))

    codes = ",".join(sorted(c for c, _, _ in MATURITY))
    n_asmt.append(["asmt_maturity", "Maturity Assessment",
                   " + ".join(mat_fws), "diagnostic",
                   sum(len(r) for r in mat_rows.values()), 0,
                   "maturityAssessment domain agents (one per domain); "
                   "results in MaturityAssessmentPage.tsx",
                   f"{MATURITY_ROUTE}/{{{codes}}}/",
                   f"{len(MATURITY)} domain agents under {MAT_REL}/, each attaching one "
                   "statement bank. The llmAssessment route also accepts GOV and END "
                   "(GOV-Govern.md, CIS-Benchmarks-Endpoint.md), but no maturity agent "
                   "dispatches them.",
                   SRC])

    mat_by_stmtid: dict[str, list[str]] = {}
    for code, agent, name in MATURITY:
        dom_id = f"dom_mat_{slug(code)}"
        path = f"{STMT_REL}/{mat_files[code]}"
        src = ds(f"src_md_{slug(code)}", path, "md",
                 f"{name} statement bank, attached by the {agent} maturity agent")
        r_sourced.append(["asmt_maturity", src, "SOURCED_FROM", SRC])
        r_has_domain.append(["asmt_maturity", dom_id, "HAS_DOMAIN", SRC])
        n_dom.append([dom_id, name, code, "maturity", len(mat_rows[code]), agent,
                      f"{MATURITY_ROUTE}/{code}/", path, SRC])

        seen_keys: set[str] = set()
        for r in mat_rows[code]:
            sid = f"stmt_mat_{slug(code)}_{slug(r['statement_id'])}"
            if sid in seen_keys:
                raise SystemExit(f"duplicate maturity statement key {sid}")
            seen_keys.add(sid)
            n_stmt.append([sid, "maturity", r["statement_id"], r["description"],
                           r["subcategory"], r["framework"], code, r["mapped"],
                           "", "", "", SRC])
            r_has_statement.append([dom_id, sid, "HAS_STATEMENT", SRC])
            if r["subcategory"]:
                r_in_sub.append([sid, subcat_id(r["framework"], r["subcategory"]),
                                 "IN_SUBCATEGORY", SRC])
            mat_by_stmtid.setdefault(r["statement_id"], []).append(sid)

    # ALSO_IN: each Expert statement -> maturity statements sharing its id
    for sid, stmt_id in exp_stmt_ids:
        for msid in mat_by_stmtid.get(stmt_id, []):
            r_also_in.append([sid, msid, "ALSO_IN", stmt_id, SRC])

    # ===================== emit shared-taxonomy nodes ===================
    n_sub = [[i, path, fw, SRC] for (fw, path), i in subcats.items()]
    n_thr = [[i, text, SRC] for text, i in threats.items()]
    n_fw = [["fw_hipaa", "HIPAA", "HIPAA Security Rule citations", SRC],
            ["fw_nist_csf", "NIST CSF", "NIST Cybersecurity Framework subcategories", SRC],
            ["fw_hph_cpg", "HPH CPG", "HPH Cybersecurity Performance Goals", SRC],
            ["fw_hicp", "HICP", "Health Industry Cybersecurity Practices", SRC]]

    # ============================ write =================================
    write("nodes_Assessment.csv",
          ["assessment_id", "name", "framework", "kind", "item_count",
           "vulnerability_count", "ui", "routes", "notes", "source_document"], n_asmt)
    write("nodes_DataSource.csv",
          ["datasource_id", "path", "format", "note", "source_document"], n_ds)
    write("nodes_Section.csv",
          ["section_id", "name", "label", "title", "question_count",
           "vulnerability_count", "source_document"], n_sec)
    write("nodes_Question.csv",
          ["question_id", "label", "section_id", "text", "option_count",
           "source_document"], n_q)
    write("nodes_AnswerOption.csv",
          ["answeroption_id", "question_id", "ordinal", "text", "education",
           "reference", "next", "source_document"], n_opt)
    write("nodes_Vulnerability.csv",
          ["vulnerability_id", "label", "section_id", "title", "threat_count",
           "source_document"], n_vuln)
    write("nodes_Threat.csv", ["threat_id", "text", "source_document"], n_thr)
    write("nodes_ReferencedFramework.csv",
          ["referencedframework_id", "name", "description", "source_document"], n_fw)
    write("nodes_Domain.csv",
          ["domain_id", "name", "code", "domain_kind", "statement_count", "agent",
           "route", "source_path", "source_document"], n_dom)
    write("nodes_Statement.csv",
          ["statement_id_key", "assessment", "statement_id", "description",
           "subcategory", "framework", "domain", "mapped_domains", "function",
           "options", "recommended_option", "source_document"], n_stmt)
    write("nodes_Subcategory.csv",
          ["subcategory_id", "path", "framework", "source_document"], n_sub)
    write("nodes_SupersededText.csv",
          ["supersededtext_id", "label", "section_id", "text", "source_document"],
          n_sup)

    write("rels_HAS_SECTION.csv", ["source_id", "target_id", "rel_type",
                                   "source_document"], r_has_section)
    write("rels_HAS_QUESTION.csv", ["source_id", "target_id", "rel_type",
                                    "source_document"], r_has_question)
    write("rels_HAS_OPTION.csv", ["source_id", "target_id", "rel_type",
                                  "source_document"], r_has_option)
    write("rels_LEADS_TO.csv", ["source_id", "target_id", "rel_type",
                                "next_label", "source_document"], r_leads_to)
    write("rels_HAS_VULNERABILITY.csv", ["source_id", "target_id", "rel_type",
                                         "source_document"], r_has_vuln)
    write("rels_HAS_THREAT.csv", ["source_id", "target_id", "rel_type",
                                  "source_document"], r_has_threat)
    write("rels_CITES.csv", ["source_id", "target_id", "rel_type", "citation",
                             "source_document"], r_cites)
    write("rels_HAS_DOMAIN.csv", ["source_id", "target_id", "rel_type",
                                  "source_document"], r_has_domain)
    write("rels_HAS_STATEMENT.csv", ["source_id", "target_id", "rel_type",
                                     "source_document"], r_has_statement)
    write("rels_IN_SUBCATEGORY.csv", ["source_id", "target_id", "rel_type",
                                      "source_document"], r_in_sub)
    write("rels_ALSO_IN.csv", ["source_id", "target_id", "rel_type",
                               "statement_id", "source_document"], r_also_in)
    write("rels_SOURCED_FROM.csv", ["source_id", "target_id", "rel_type",
                                    "source_document"], r_sourced)
    write("rels_SUPERSEDES.csv", ["source_id", "target_id", "rel_type",
                                  "source_document"], r_supersedes)
    write("rels_HAD_PRIOR_TEXT.csv", ["source_id", "target_id", "rel_type",
                                      "source_document"], r_prior)
    write("rels_FROM_SOURCE.csv", ["source_id", "target_id", "rel_type",
                                   "source_document"], r_from_src)

    nodes = [n_asmt, n_ds, n_sec, n_q, n_opt, n_vuln, n_thr, n_fw, n_dom, n_stmt,
             n_sub, n_sup]
    rels = [r_has_section, r_has_question, r_has_option, r_leads_to, r_has_vuln,
            r_has_threat, r_cites, r_has_domain, r_has_statement, r_in_sub,
            r_also_in, r_sourced, r_supersedes, r_prior, r_from_src]
    print(f"\n  TOTAL {sum(map(len, nodes))} nodes / {sum(map(len, rels))} relationships")


if __name__ == "__main__":
    print("reading DTOP-OLD assessment banks")
    main()
