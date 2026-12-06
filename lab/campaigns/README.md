# Campaign specs

One JSON file per pre-registered campaign. The filename is
`<strategy>-<idea>.json`; the `campaign` field must be unique and stable, because it
keys the registry and the report.

- Write the spec **before** the first run.
- Do not add configurations after seeing a result.
- `_template.json` is a schema example, not an experiment. Never run it.

The protocol, gates and the agent instruction are in `../research/campaign.md`.
