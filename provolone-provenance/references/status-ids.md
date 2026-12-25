# Status ids

How to mint the id of a status (`ZE4`, `ZE12`, `ZE14`, `ZE60`). Read it when you write a generator or when ids must be recomputed; for named entities (projects, steps, software, objects) the slug rule in [`common.md`](common.md#base-iri-and-slugs) is enough.

A status gets a **hash** of the values that make the assertion unique:

1. Build a canonical key: the defining values as full, expanded IRIs (no prefixes), in a fixed order, joined with `|`.

   | Status | Key |
   | --- | --- |
   | `ZE4` Classificatory | `{step IRI}\|{target URI}\|{class label IRI}` |
   | `ZE14` Similarity | `{step IRI}\|{target A}\|{target B}`, with the two targets sorted if similarity is symmetric |
   | `ZE12`, `ZE60`, others | `{step IRI}`, then the status's defining values (target, referent, place, …) in an order you document |

2. Hash the UTF-8 key with BLAKE2b, 20-byte digest, and use the 40-character hex string as `{id}`:

   ```python
   from hashlib import blake2b

   def status_id(*iris: str) -> str:
       return blake2b("|".join(iris).encode("utf-8"), digest_size=20).hexdigest()

   status_id(
       "https://resource.swissartresearch.net/sari-image-classification/digitalreading/prediction",
       "https://resource.gta.arch.ethz.ch/digitalobject/286326",
       "https://resource.swissartresearch.net/type/classification/machine-produced-document",
   )  # → ex:classificatorystatus/{this hash}
   ```

3. Document the key (fields, order, separator) next to the generator, so anyone can recompute an ID from the data.

Including the step IRI keeps different runs apart, and including the label keeps multiple labels on one target apart.

**Reusing an existing per-item hash is fine** if it is unique per assertion within the project namespace. GRP does this: its status IDs are the images' `localIdentifier`, which `sari-iiif-clip-search` computes as BLAKE2b (20-byte digest) of the **IIIF URL string**, not of the image content. That is unique because GRP stores one prediction per image, but it changes if an IIIF URL is renamed, and it would collide if the pipeline stored several labels per image or a second run reused the IDs.

For thousands of statuses, see [Large outputs](output.md#large-outputs-template-plus-generator).
