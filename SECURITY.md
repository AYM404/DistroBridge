# Security

## System inventory

Use `scan` without sudo. It reads installed metadata through fixed queries and local files. Each query has a 30-second subprocess deadline and a 16 MiB output limit. No package transactions or repository refreshes are requested. The scanner trusts the operating system's installed tools and package databases.

Metadata files use bounded reads through directory descriptors with symlink following disabled on Linux. Optional DNF and Zypper reason queries require Bubblewrap with isolated networking and a read-only host mount. Unsupported configurations fall back to local evidence or unknown reasons. Package names, version and architecture fields must pass allowlists before CSV export. Formula-like prefixes are excluded. Inventory and profile writes use exclusive creation with owner-only permissions on POSIX systems.

The static page imports a file only after selection. It checks the schema, source mappings and size, displays text without interpreting it as markup and keeps the inventory out of local storage, history and share links. Its content security policy allows the bundled script by hash and disables network connections. Validation cannot prove who created a file. Review selected apps before using any profile.

Do not attach actual inventories to public bug reports. Replace software and system metadata with minimal synthetic examples. Delete exported files yourself when finished.

Security fixes target the latest public release. Please [report a vulnerability privately](https://github.com/AYM404/DistroBridge/security/advisories/new). Include a minimal reproduction, affected platform and expected behavior. Remove credentials and personal details. Do not post sensitive reports in public issues.

The browser never executes pasted commands. Translation previews are advisory. Local CLI restores can install packages. Use `--dry-run` and inspect all package names and sources before applying a plan.
