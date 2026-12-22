# Artifact tools

The user's Claude has one of these tool sets. Use whichever is present.

| Need | Built-in Artifact tool | claude-artifacts tools |
|---|---|---|
| create the page | publish (new) | `publish_files` with `files: [{as: "index.html", path: PAGE}]`, `title: "Job Hunt"`, `icon: "briefcase"` |
| update the page | publish with slug | `publish_files` with `slug`, `base_version` from `get_artifact` |
| declare capabilities | declare | `read_declaration` → `declare_capabilities` |
| read data | read_db | `db_get` (one doc), `db_list` / `db_query` (collection) |
| write data | write_db | `db_write` |
| upload the PDF | upload asset | `upload_asset` |

Rules:
- New page: publish first, then declare capabilities. Updating the page: publish, then check the declaration is unchanged.
- Every write to a document that exists needs its current version (`ifVersion`). Read first. If a write is refused for a version conflict, read again and resend; never drop the user's data.
- At most 50 ops per write call; wait 2 seconds between calls; one call at a time.
- Never put secrets in the database.
