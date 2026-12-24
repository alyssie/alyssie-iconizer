# DNA lifecycle and release rules

One active named/versioned DNA per collection chat is recommended. The package, not chat history, is authoritative. Never silently load latest or change an approved profile. Use exact ID/version and verified reference files. Draft → user approval → locked snapshot. The CLI lock checksum covers canonical profile data, grammar and designated reference/motif files; it detects accidental edits, not deliberate rewriting of all files.

- New icon: same DNA, new asset manifest; approved anchors unchanged.
- Inconsistent icon: repair the output, not the locked profile.
- Locked clarification: propose a patch draft, compare changes and ask approval.
- Compatible new variant: minor revision or separately named derived profile with pinned parent, explain overrides and approval.
- Breaking visual change: new major version or new DNA ID; recommend a new chat. Preserve the old package; never silently migrate projects.
- New theme: recommend independent DNA, no rules inherited by default.

The revise CLI creates a new materialized draft in a separate directory. Parent data is a provenance pointer; no remote file lookup or automatic inheritance resolution. For a differently named child, create a draft, retain trusted parent ID/version/checksum, explicitly copy compatible rules, document overrides, and approve independently. Never treat a proposed new version as locked until the user approved it. Keep reference files outside mutable output icons.

Store production packages outside the public generator checkout. Commit/publish only authorized files. Export ZIPs are local; public publication is a separate user-approved action identifying assets, audience, destination, version and permission terms. Inspect third-party rights/provenance; the generator is free to use under the [Free Use License](../LICENSE), including for commercial workflows and original output resale; generator redistribution remains restricted. Do not invent product licenses. Private/commercial assets stay in separate storage. Propose generator changes only when generalizable; use reviewed changes, tests, regression and user approval before publication.
