<!-- ops-sync:begin — synced from portolan-sdi/portolan-ops. Edit there, not here. -->
# Portolan agent norms

All agents MUST read this document before starting work, with no exceptions, ever. (Claude Code does not read `AGENTS.md` but imports this file via a one-line `CLAUDE.md`.) Most of this content is synced downstream from `portolan-ops`. Put repo-specific instructions in `AGENTS.md`, never in `CLAUDE.md`, which the sync overwrites.

## Ground rules

Before you start work, read [norms/repos.md](https://github.com/portolan-sdi/portolan-ops/blob/main/norms/repos.md). Also read each norm the task touches: [norms/ci.md](https://github.com/portolan-sdi/portolan-ops/blob/main/norms/ci.md) for a workflow or CI change, [norms/prose.md](https://github.com/portolan-sdi/portolan-ops/blob/main/norms/prose.md) for prose you publish, and [norms/docs.md](https://github.com/portolan-sdi/portolan-ops/blob/main/norms/docs.md) for docs. The [policies](https://github.com/portolan-sdi/portolan-ops/blob/main/policies/) cover contribution, conduct, AI use, and security. Read the policy a task touches. Report a vulnerability as [SECURITY.md](https://github.com/portolan-sdi/portolan-ops/blob/main/policies/SECURITY.md) says.

The [portolan-spec](https://github.com/portolan-sdi/portolan-spec) repo is the absolute ground truth for the Portolan spec. All other tools are downstream of it.

Before documenting any command, flag, or API, verify that it exists.

Use conventional commits always.

All tickets and PRs MUST follow the [templates](https://github.com/portolan-sdi/portolan-ops/blob/main/templates/).

GitHub applies issue forms only in the web UI. With `gh issue create`, write each form field as a `### <field label>` heading, in the form's order. Include each field the selected form requires. When the form has a Priority field, give one of `P0` to `P3` from the [priority rubric](https://github.com/portolan-sdi/portolan-ops/blob/main/norms/repos.md#priority). Pass the form's type label with `--label`, and pass the body with `--body-file`.

## Org-wide facts

The canonical homepage is <https://www.portolan-sdi.org/>.

Community discussion happens in the [Portolan Google Group](https://groups.google.com/g/portolan) and the [Portolan channel](https://cloudnativegeo.slack.com/archives/C0A1JBH9529) in Cloud-Native Geo Slack. Planning happens in [org-level GitHub projects](https://github.com/orgs/portolan-sdi/projects/1).

Files between `ops-sync` markers are synced from [portolan-ops](https://github.com/portolan-sdi/portolan-ops). They are overwritten on every sync run. To change one, edit it in portolan-ops.

One canonical home per fact. If a value like a color, URL, or policy line exists in portolan-ops, link to it rather than copying it.
<!-- ops-sync:end -->

# NEX-GDDP-CMIP6: git-backed Portolan mirror

The tools and the tracked metadata of a Portolan catalog of NASA's
NEX-GDDP-CMIP6 COG subset (`s3://nex-gddp-cmip6-cog`) and the NetCDF files
those COGs were cut from (`s3://nex-gddp-cmip6`), both public, anonymous,
us-west-2 buckets on the Registry of Open Data on AWS. Published to
`s3://portolan-mirrors/nex-gddp-cmip6` and served at
<https://data.source.coop/portolan-mirrors/nex-gddp-cmip6/catalog.json>.
Tracking issue: [portolan-data#109](https://github.com/portolan-sdi/portolan-data/issues/109).
Contact: nissim@radiant.earth.

NASA's COGs (1,633,105 files, 1.81 TB) and NetCDF files are never copied.
The catalog publishes only metadata, stac-geoparquet indexes, classed
overview COGs, styles, thumbnails and docs (about 86 MB).

### Edit the generator, not its output

`tools/build_catalog.py` writes every STAC object, index and style;
`tools/docs.py` writes every `README.md` and `AGENTS.md` under `catalog/`;
`tools/make_overview.py` the overview COGs; `tools/make_thumbnail.py` the
thumbnails. Nothing under `catalog/` is hand-written. Variable names, units
and overview classes live in `tools/variables.json` (units from the NetCDF
variable attributes; the monthly `pr` unit was measured). Item JSON,
`cogs.parquet`, `items.parquet` and `overview-*.tif` are git-ignored: built
and published, never committed. The 1.6 million COG items exist only as
stac-geoparquet rows, never as JSON: keep the tree crawlable (the hosted
grader's rashid stops at about 10,000 documents).

### State

`work/state/` holds `cogs.parquet` and `netcdf.parquet` (the listings) and
`probe.json` (what the weekly probe compares). They are published under
`sync/` in the bucket, probe.json last. Tracked in git: `tools/overviews.json`
(per overview: a digest of its source COGs, its definition, and the size and
MD5 of the COG it wrote) and `tools/updated.json` (per-collection `updated`
stamps, moved only when a collection's inputs change). With those,
`tools/build_catalog.py --from-published` rebuilds the tracked tree exactly,
with no listing and no reads of NASA's files. Never hand-edit the state or
the records; commit the records and stamps with the tree they built.

### Publishing

CI publishes: `.github/workflows/sync.yml` (after a change upstream) and
`.github/workflows/publish.yml` (on every push to main, while that commit is
still the tip), both with the org's OIDC role. By hand from the VM, through
the `source-coop-proxy` AWS profile (`credential_process = source-coop
creds`). Do not export `source-coop creds` into the shell: with keys in the
environment the tools drop the profile's endpoint and write to AWS S3.

```bash
AWS_PROFILE=source-coop-proxy .venv/bin/python tools/publish.py --via-proxy --confirm \
  && AWS_PROFILE=source-coop-proxy .venv/bin/python tools/publish_state.py --via-proxy --confirm
```

`tools/publish.py` runs `tools/preflight.py` first, uploads only changed
files and never deletes.

### Validation

`python tests/run_all.py` after a build (rashid, stac-node-validator, links,
publish contract, generated indexes, sync logic). `DOCS_BASE=catalog python
tests/test_doc_queries.py` runs the documented queries against the local
tree. Never run `portolan check` or rashid with the data pass on this tree:
it would read 1.6 million COGs.

### Upstream facts that are easy to get wrong

- Two models only have COGs (GFDL-CM4 r1i1p1f1 gr1, GISS-E2-1-G r1i1p1f2
  gn); scenarios historical, ssp245, ssp585.
- The daily COGs were cut from NetCDF v1.0 (checked: the COG equals v1.0 and
  differs from v1.1 and v2.0 for GFDL-CM4 pr 2015-01-01).
- Monthly `ensemble-*` COGs: SSPs end in 2099; tas and tasmin SSP5-8.5 lack
  2096 and 2093; `pr` is mm per month; NASA calls them "aggregations across both
  models", but for July 2000 tas the median is neither the median of the two
  models' monthly means nor of their pooled daily values (check in the root
  guide); other methods are untested, so inputs and method are unresolved.
- Some daily partitions lack a few days (listed per item in `nexgddp:missing`).
- The crossing COGs hold calendar years 2005 to 2101, not a count of years;
  the meaning of 2101 is undocumented, so labels say "meaning unconfirmed".
- The v1.0 NetCDF attribute `cmip6_license` still says CC-BY-SA 4.0; NASA's
  CC0 statement (September 2022) supersedes it.
