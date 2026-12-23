# MRC R4 — fila técnica isolada
Candidate only, standalone native MRC command (no HTTP route, no GUI/installed version claims). Python stdlib; run at repository root:
```
python programa/ferramentas/sensores_sinteticos_jobs.py import-experience
python programa/ferramentas/sensores_sinteticos_jobs.py enqueue
python programa/ferramentas/sensores_sinteticos_jobs.py work-once
python programa/ferramentas/sensores_sinteticos_jobs.py status
```
Single isolated SQLite under this experiment's .local_queue; excluded from publication. The CLI accepts only four commands, no paths, external data, network, seed overrides, code, weights, or arbitrary projects. Completion and single execution event are atomic; interrupted uncommitted update recovered before calculation. A crash during calculation could recompute uncommitted work, not duplicate committed evidence. No old experiment was executed. Two initial import attempts failed before transaction because sparse checkout omitted R3, restored and successful imports performed after new job. 21 cases imported / 0 duplicates on second import; imported case identity is SHA-256 of canonical [evidence_hash,scenario]; crosswalk maps old R3 index identifiers to those exact case identities. External consumers must normalize aliases before upsert. Local importer has only its own isolated tables, no existing graph or queue. No assertion of automatic transfer to installed program. 
Reserve 20 null/20 planted: unguarded 5 false alerts, 20 planted alerts; guarded abstains 13+13, 2/7 conditional null alerts, 7/20 planted detection. No gain demonstrated; high false alert and low coverage; this is a plumbing example, NOT a scientifically validated sensor detector. No need to rerun the completed job to import aggregate receipt. SHA in work-once.json is canonical embedded evidence hash, separate from file hash.
