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
140 packed families with their font files, licence and notices: path, size, SHA-256 and role. The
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

`export` lays out unchanged files for a file server and uploads nothing. It selects the
licences whose terms have been checked for hosting: `OFL-1.1`, `Apache-2.0`, `CC0-1.0`, `MIT` and
`LPPL-1.3c` ([record](../Catalog/FontQA-Q25-licence-decisions.json)). Every other licence must be
named with `--license` after the same check. Fonts are not subset, converted or renamed here: with a
Reserved Font Name that would be a modified version. Goudy Initialen OT is a conversion with its own
name, and its `CHANGES.txt` travels with it.

## File server

One server can hold the files of several providers. Every address contains the file's digest, so
they can't collide, and a host needs one base for all of them.

```sh
Tools/upload_delivery.sh <directory> [--dry-run]       # add an exported tree to an S3-compatible bucket
python3 Tools/check_delivery.py <base> [--index <file>]  # fetch every file, compare it with the index
```

The upload only adds files. It stops if an address already holds other bytes, and it never deletes.
The check also reads the index of another provider, and fails if a font whose licence is not selected
is served. It uses the same licences as `export` unless others are named.

The workflow **Deliver fonts** runs both by hand on `main`. It needs the environment `delivery` with

| Kind | Name | Value |
| --- | --- | --- |
| Variable | `DELIVERY_ENDPOINT` | S3 endpoint, for Cloudflare R2 `https://<account id>.r2.cloudflarestorage.com` |
| Variable | `DELIVERY_BUCKET` | Bucket name |
| Variable | `DELIVERY_BASE` | Public address, for example `https://assets.example.org` |
| Secret | `DELIVERY_ACCESS_KEY_ID` | Key that may read and write objects in this bucket only |
| Secret | `DELIVERY_SECRET_ACCESS_KEY` | Its secret |

Add a required reviewer to the environment, so that no run starts without approval. The bucket needs
a CORS rule that allows `GET` and `HEAD` from every origin; web pages can't use the fonts without it.
