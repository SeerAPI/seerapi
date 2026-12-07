# Shared Release and API discovery

The core SeerAPI database, base `pet_body` data and the correction assets
remain separate. The calculator and other clients opt in to corrections
without rewriting their official portrait caches. No separate patch tag
is required.

## Publish one manifest

1. Check the active rows against the new official release inputs. A missing
   baseline or changed fingerprint does not prove the artwork is fixed.
   Revalidate a changed row before applying it again. Keep `15829` conditional:
   it is absent from the v5 asset inventory, and only a client with matching
   official portrait and model evidence may apply it.
2. Export the verified directory and attach its unchanged manifest bytes to
   the existing data Release as `portrait-corrections-manifest.json`. Attach
   the referenced `portrait-<id>.png` files beside it. Filenames are additive;
   the database, its checksum and its verification marker are unchanged.
3. After the data release has passed its original verification gate, run
   `publication.py` with the released database SHA256, the local manifest
   and the manifest's HTTPS Release URL. Read back the actual database digest,
   manifest and PNGs. Check file and decoded pixel hashes against the frozen
   inputs before exposing the index.
4. Attach the generated `portrait-corrections-index.json` to that same
   Release and expose **the exact same index bytes** from the API, for example
   `/v1/data/portrait-corrections-index.json` on a static v1 data service.
   The API serves discovery data only; there is one correction manifest,
   not an independent copy of the correction rules.

## Consume and retire

The client can resolve either index to the same manifest revision and SHA256.
When both entry points are available, they must designate the same publication
and manifest digest before the client presents their results as equivalent.
Fetch the manifest and verify its exact digest before trusting its image
references. If the Release tag is updated mid-read, a mismatch is a transient
failure: retain installed data and retry from a fresh index. No new correction
is applied on discovery or when proofs do not match. Show the matching rows
for selection, double-check the assets on install, and retain approved bytes
locally. Missing or stale official proofs fall back to the original rendering.

When the official fix is verified, publish a replacement manifest omitting
that row. An empty manifest can explicitly retire the last correction. Do not
fall back to a previous correction catalog just because a new one is empty.

This contract does not deploy an endpoint. Release workflow wiring and API
hosting are separate deployment steps, and the public SeerAPI host requires
maintainer approval.
