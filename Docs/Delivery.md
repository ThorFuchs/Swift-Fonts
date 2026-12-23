# Delivering single families

A host can link a pack product, or fetch single families while it runs. Both end in the same
`FontCatalog`, with the same exact face identities.

```swift
let catalog = try FontCatalog.bundled().adding(families: ["gentium": folder])
```

`folder` holds `gentium/…`, the paths of the projection. A family without files keeps answering
`.packNotLinked`, also when other families of its pack are installed. Linked files win over added
ones. `verify(_:)` checks the bytes of both alike.

## Index

`FontLibrary.deliveryIndex` is a JSON file in the base bundle (`resource-index/1`). It lists the
141 packed families with their font files, licence and notices: path, size, SHA-256 and role. The
host therefore knows size, licence and digests before it contacts anyone. The five base families
are always bundled and not listed.

A file's address is `<base>/files/<sha256>/<file name>`. The base is the host's setting and is
written neither here nor in a document. An address never changes its content; a changed font gets a
new one, and the old one can stay for documents that still name the old digest.

This package downloads nothing. Swift-Styles offers `ResourceDelivery` for fetching and installing.

## Maintaining

```sh
python3 Tools/build_delivery_index.py build     # after build_runtime_packs.py
python3 Tools/build_delivery_index.py verify    # in CI
python3 Tools/build_delivery_index.py export <directory> [--family gentium]
```

`export` lays out unchanged files for a file server and uploads nothing. It selects only families
recorded as `OFL-1.1`. Every other licence must be named with `--license` after its terms have been
checked. Fonts are not subset, converted or renamed: with a Reserved Font Name that would be a
modified version.
