# Changelog

## 3.5.0

- Separate catalog recognition from destination portability in the scanner and website. Prevent exporting incompatible selections for a chosen target.
- Add inventory sorting, duplicate detection, package classification and more curated development tools.
- Read available DNF and Zypper installation reasons. Skip RPM signing keys and inactive Snap revisions. Handle closed pipes quietly.
- Preserve inventory and portable profile formats.

- Inspect Linux identities and reported flavors, scan installed software without package changes and export JSON or CSV.
- Review inventories offline, filter unmapped records and export selected portable profiles.
- Restrict browser script execution to the bundled script using a build-time hash.

## Initial public release

- Preview Linux package commands and compare destinations offline.
- Browse package mappings, presets and the distribution guide.
- Export and review migration profiles with the Python CLI.
- Check [translation results](docs/CORPUS.md) and [Arch build evidence](docs/AUR-BUILDS.md).
