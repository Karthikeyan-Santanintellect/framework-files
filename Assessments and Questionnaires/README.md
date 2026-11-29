# Assessments and Questionnaires

Node and relationship CSVs for the three assessment question banks that ship
inside the **DTOP-OLD** project, extracted from (paths relative to the DTOP-OLD
root):

```
client/src/data/sraFullData.json            HIPAA SRA, canonical (imported by RiskQuestionnairePage.tsx)
client/src/data/sraQuestionsData.json       HIPAA SRA, older question set (superseded, not imported)
client/src/data/sraVulnerabilitiesData.json HIPAA SRA, vulnerability stub (superseded, not imported)
client/src/data/cprm_statements.json        Expert Questionnaire (loaded by client/src/lib/expert-statements.ts)
client/src/data/cri_statements.json         its CRI-only subset (superseded, not imported)
server/services/agents/domains/assessments/llmAssessment/statments/
    IAM-Identity-and-Access-Management.md          Maturity, IdentityProvider agent
    INS-Infrastructure-and-Network-Security.md     Maturity, NetworkSecurity agent
    APS-Application-and-Product-Security.md        Maturity, ApplicationSecurity agent
    CPS-Cloud-and-Platform-Security.md             Maturity, CloudSecurityPosture agent
    CDR-Cyber-Defence-and-Resilience.md            Maturity, CyberDefenceResilience agent
    DPP-Data-Privacy-Protection-and-Governance.md  Maturity, DataGovernanceAndPrivacy agent
    TPR-Third-Party-or-Supply-Chain-Risk.md        Maturity, ThirdPartyRisk agent
    PPS-Personnel-and-Physical-Security.md         Maturity, HumanResources agent
    AIS-AI-Safety-and-Security.md                  Maturity, AiSecurity agent
```

**4,915 nodes · 11,625 relationships** across three assessments.

The CSVs follow the same convention as the other folders in this repository:
the first column of a `nodes_<Label>.csv` is `<label>_id`, and every
`rels_<TYPE>.csv` is `source_id,target_id,rel_type` plus any edge properties.
They are loaded by [App_new/assessments_questionnaires.py](../App_new/assessments_questionnaires.py)
under `framework_id = 'ASSESSMENTS_QUESTIONNAIRES'`, anchor label
`:AssessmentNode`, with an `:AssessmentCatalog` root. The loader reads the CSVs
from GitHub (branch `gautham`), so push before loading.

Regenerate with:

```bash
python "Assessments and Questionnaires/build_csvs.py"
```

## The three assessments

| Assessment | Items | UI | Routes | Structure |
|---|---:|---|---|---|
| HIPAA Security Risk Assessment (SRA) | 125 questions | `SraPage.tsx`, `RiskQuestionnairePage.tsx` | `/risk-intelligence/security-risk-assessment`, `/risk-intelligence/risk-questionnaire` | 7 sections · 484 branching answer options · 40 vulnerabilities · 148 distinct threats |
| Expert Questionnaire | 1,270 statements | `ExpertQuestionnaireTab.tsx`, `MaturityAssessmentPage.tsx` | `/governance/security-maturity` | 10 DTOM domains (IAM, INS, APS, CPS, CDR, DPP, TPR, PPS, AIS, GEN) · 9 frameworks |
| Maturity Assessment | 1,931 statements | maturityAssessment domain agents; results in `MaturityAssessmentPage.tsx` | `/dtop/api/v3/maturity-assessment/{AIS,APS,CDR,CPS,DPP,IAM,INS,PPS,TPR}/` | 9 DTOM domains, one bank per agent · 1,228 distinct statement ids · 9 frameworks |

Client routes take an optional `/:roleSlug` prefix. The legacy `/sra`,
`/sra/questions` and `/sra/questionnaire` routes redirect to the two SRA routes,
and `/management/maturity-assessment` redirects to `/governance/security-maturity`.

The Expert Questionnaire's `framework` is the UI's `COMBINED_FRAMEWORK_LABEL`,
"CRI Profile v2.2 + NIST Privacy Framework + CRA, CSA, CIS and AI framework DTOM
mappings". The Maturity Assessment's lists the frameworks found in its 9 banks.

| Framework | Expert | Maturity |
|---|---:|---:|
| CRI Profile v2.2 | 318 | 516 |
| NIST Privacy Framework | 309 | 606 |
| CRA Profile | 148 | 148 |
| CSA Profile | 136 | 136 |
| CIS Profile | 110 | 110 |
| MITRE SAFE-AI | 100 | 198 |
| NIST AI RMF 1.0 | 72 | 97 |
| OWASP AI Exchange | 55 | 102 |
| CSA Master Framework Taxonomy | 22 | 18 |
| **total** | **1,270** | **1,931** |

## Node files

| File | Rows | What it holds |
|---|---:|---|
| `nodes_Assessment.csv` | 3 | The three assessments, with item counts, UI components and routes |
| `nodes_DataSource.csv` | 14 | Every source file, canonical and superseded |
| `nodes_Section.csv` | 7 | SRA sections (`name` is the section title) |
| `nodes_Question.csv` | 125 | SRA questions, keyed by section |
| `nodes_AnswerOption.csv` | 484 | SRA answer options with their education text, framework references and `next` branch |
| `nodes_Vulnerability.csv` | 40 | SRA vulnerabilities |
| `nodes_Threat.csv` | 148 | Distinct SRA threat descriptions (206 uses deduplicated) |
| `nodes_ReferencedFramework.csv` | 4 | HIPAA, NIST CSF, HPH CPG, HICP, cited by every SRA option |
| `nodes_Domain.csv` | 19 | 10 Expert domains + 9 maturity domains, each with `name` and `code`; maturity domains also carry their `agent`, `route` and bank `source_path` |
| `nodes_Statement.csv` | 3,201 | 1,270 Expert + 1,931 maturity diagnostic statements, each with its `framework`, `subcategory` and `mapped_domains` |
| `nodes_Subcategory.csv` | 859 | Function / Category / Subcategory paths, keyed by (framework, path) and shared by both statement sets |
| `nodes_SupersededText.csv` | 11 | Prior wording of the 11 SRA questions that changed |

## Relationship files

| File | Rows | Meaning |
|---|---:|---|
| `rels_HAS_SECTION.csv` | 7 | Assessment → Section |
| `rels_HAS_QUESTION.csv` | 125 | Section → Question |
| `rels_HAS_OPTION.csv` | 484 | Question → AnswerOption |
| `rels_LEADS_TO.csv` | 439 | AnswerOption → next Question (branching flow; 45 options end the section) |
| `rels_HAS_VULNERABILITY.csv` | 40 | Section → Vulnerability |
| `rels_HAS_THREAT.csv` | 206 | Vulnerability → Threat |
| `rels_CITES.csv` | 1,936 | AnswerOption → ReferencedFramework, with the citation text on the edge |
| `rels_HAS_DOMAIN.csv` | 19 | Assessment → Domain |
| `rels_HAS_STATEMENT.csv` | 3,201 | Domain → Statement |
| `rels_IN_SUBCATEGORY.csv` | 3,201 | Statement → Subcategory |
| `rels_ALSO_IN.csv` | 1,931 | Expert Statement → maturity Statement(s) sharing its statement id |
| `rels_SOURCED_FROM.csv` | 11 | Assessment → DataSource (SRA 1, Expert 1, Maturity 9) |
| `rels_SUPERSEDES.csv` | 3 | Canonical source → superseded file (sraFullData → sraQuestionsData and sraVulnerabilitiesData; cprm_statements → cri_statements) |
| `rels_HAD_PRIOR_TEXT.csv` | 11 | Question → SupersededText |
| `rels_FROM_SOURCE.csv` | 11 | SupersededText → the older DataSource |

## Decisions the data forced

### 1. SRA question ids are section-scoped

`Q1` is a different question in every section: there are 125 questions but only
30 distinct ids. Questions are therefore keyed by **(section, id)**
(`sra_s1_q1`, `sra_s2_q1`, …), and each option's `next` value is resolved to a
question **within the same section**. 439 options branch to another question; 45
end the section (`next = END`).

### 2. Maturity has one bank per domain agent, and one statement per (domain, id)

The maturity dispatcher (`maturityAssessment/app.py`) runs nine domain agents,
and each agent's `constant.py` attaches exactly one statement bank. The build
reads that attachment from each `constant.py` rather than assuming it. Each bank
is a five-column table: `Statement Id | Framework | Function / Category /
Subcategory | Diagnostic Statement | All Mapped DTOM Domains`.

A statement id that applies to several domains appears in each of their banks,
worded for that domain's team (541 of the 1,228 ids appear in more than one
bank). Statements are keyed by **(domain, id)**, e.g. `stmt_mat_ais_pr_ir_01_07`.

The other files in the `statments/` folder are not modelled: `All-Statements.md`
and `Summary.md` are roll-ups of the same catalogue, `Tag-Mapping.md` is a
subject-tag → domain table, and no maturity agent attaches `GOV-Govern.md` or
`CIS-Benchmarks-Endpoint.md`. The llmAssessment route does accept `GOV` and
`END` for those two banks, but the maturity dispatcher never sends them.

### 3. No subject tags, and no MAPPED_TO_DOMAIN edge

The banks no longer carry subject tags. `Summary.md` says so, and
`Tag-Mapping.md` maps each tag to a domain, not to a statement, so the earlier
`SubjectTag` label and `TAGGED` edges are gone.

"All Mapped DTOM Domains" is kept verbatim as the `mapped_domains` property. On
every one of the 1,931 rows it equals the set of banks (plus `GOV-Govern.md`)
that hold the same id, so a `MAPPED_TO_DOMAIN` edge would only repeat
`HAS_STATEMENT` plus the shared `statement_id`, and none is emitted.

### 4. The Expert Questionnaire answers the whole CPRM catalogue

`ExpertQuestionnaireTab.tsx` sets `criStatements = allStatements`, and
`expert-statements.ts` loads `cprm_statements.json`, so users answer all 1,270
statements across 9 frameworks. `cri_statements.json` is exactly that file's 318
CRI Profile v2.2 rows, with the same ids, categories and text. Nothing imports it
any more, so it is a `DataSource` that `cprm_statements.json` `SUPERSEDES`. It
is not a source of the assessment.

Expert domain names come from `DOMAIN_FULL_NAMES` in `expert-statements.ts`, and
maturity domain names from `DOMAIN_NAMES` in `maturityAssessment/app.py`. The two
differ slightly for APS and TPR. The Expert Questionnaire also has a GEN domain
(49 statements) with no maturity bank.

### 5. Expert and Maturity share statement ids and subcategories

Every one of the 1,228 maturity statement ids is also an Expert statement. The
overlap is emitted as **1,931 `ALSO_IN` edges**, one for each maturity statement.
The 42 Expert statements with no maturity counterpart are all in GEN.

Subcategory paths are framework-specific. The same text, for example
`PROTECT / Platform Security / Configuration Management`, occurs under both CRA
and CRI, so a `Subcategory` is keyed by **(framework, path)**. All 851 maturity
subcategories are among the 859 Expert ones, so the taxonomy is one set of
nodes.

### 6. Superseded files are kept as history, not duplicates

`sraFullData.json` is the canonical SRA bank. The older `sraQuestionsData.json`
and the `sraVulnerabilitiesData.json` stub are `DataSource` nodes that the
canonical source `SUPERSEDES`. The only content carried forward from the older
file is the **11 questions whose wording changed**, as `SupersededText` nodes
linked to the current question by `HAD_PRIOR_TEXT`.

## Fidelity

`build_csvs.py` copies text through unchanged. Question, option, statement,
threat and education text are verbatim. For maturity statements, only the
leading `"<Statement Id>: "` is removed from the Diagnostic Statement, since the
id is its own column. The only derived values are counts and deterministic ids
(a slug, or an md5 prefix for deduplicated threats and subcategories).

The build stops if an agent attaches anything other than one bank, if a bank's
heading, header, cell count, `"<id>: "` prefix or `*N rows*` trailer is wrong,
if a statement key repeats, or if a DataSource path is missing from DTOP-OLD.
The output was checked by rebuilding each source from the CSVs. All 125 SRA
questions, 484 options and 40 vulnerabilities, all 1,270 Expert statements, and
all 1,931 maturity rows (id, framework, path, `id: text`, mapped domains) match
their sources. No relationship file has a dangling endpoint, and every
DataSource path is a file tracked in DTOP-OLD.

## Differences from the other source folders

`DTOP Sources/` and `Enterprise Sources/` are flat source catalogues. This
folder is deeper. It models the **internal structure** of each assessment:
sections, branching questions and answer options, vulnerabilities and threats,
diagnostic statements and their shared taxonomy. That gives it more node labels
(12) and relationship types (15) than either catalogue.
