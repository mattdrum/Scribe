# Forms dictionary sources (dictionary id 4)

`forms-v1.json` is built by `tools/build_forms.py`. Field labels follow each form block for block.

| form | id | source |
|---|---:|---|
| ICS 213 General Message (v3) | 1 | FEMA ICS forms, https://training.fema.gov/emiweb/is/icsresource/assets/ics%20forms/ics%20form%20213,%20general%20message%20(v3).pdf |
| ICS 214 Activity Log (v3.1) | 2 | FEMA, `ics form 214, activity log (v3.1).pdf` |
| ICS 205 Incident Radio Communications Plan (v3.1) | 3 | FEMA, `ics form 205, incident radio communications plan (v3.1).pdf` |
| ICS 205A Communications List (v3) | 4 | FEMA, `ics form 205a, communications list (v3).pdf` |
| ICS 206 Medical Plan (v3) | 5 | FEMA, `ics form 206, medical plan (v3).pdf` |
| ICS 211 Incident Check-In List (v3.1) | 6 | FEMA, `ics form 211, incident check-in list (v3.1).pdf` |
| ICS 309 Communications Log | 7 | Not a NIMS form; the ARES/RACES form: https://www.scc-ares-races.org/operations/forms/go-kit/ICS-309_Comm_Log_vLATEST.pdf |
| ICS 201 Incident Briefing (v3) | 8 | FEMA, `ics form 201, incident briefing (v3).pdf` |
| ARRL Radiogram | 9 | ARRL FSD-218 (1/04) message components, https://www.arrl.org/files/file/Public%20Service/fsd218.pdf; precedences from FSD-3 |
| SKYWARN Spotter Report | 10 | NWS Weather Spotter's Field Guide (June 2011), WHO/WHAT/WHEN/WHERE and hazard details |

FEMA ICS forms are US Government works. The ICS 205 "Mode" enum keeps FEMA's A, D, M and adds the mode names amateur
plans write in that column (FM, LSB, VARA, ...).

| list | entries | source | licence |
|---|---:|---|---|
| NIMS resource typing library (RTLT) | 612 | FEMA Resource Typing Library Tool, combined public list, https://rtlt.preptoolkit.fema.gov/Public/Combined (FEMA id, kind, name, discipline, core capability, status) | US Government work |
| Incident types | 28 | OpenFEMA Disaster Declarations Summaries, `incidentType` values with record counts, https://www.fema.gov/api/open/v2/DisasterDeclarationsSummaries | US Government work |
| Incident complexity | 5 | NIMS incident complexity Types 1–5 (FEMA NIMS doctrine), short descriptions written for SCRIBE | — |
| START triage | 4 | Simple Triage and Rapid Treatment: CHEMM https://chemm.hhs.gov/incident-primer/triage/start-triage and REMM https://remm.hhs.gov/startalgotext.htm (Immediate/red, Delayed/yellow, Minor/green, Expectant/black) | US Government work |

Field ids are per form and append-only (`tools/build_forms.py --check` fails if a published id changes meaning).
