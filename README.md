# claimproof-live-checker

Free, **Apache-2.0** standalone **WebM/MP4 magic-byte validator**, **supplemental EXIF / C2PA / ELA photo inspector**, and **Chrome MV3 Side-Panel source** (zero broad `<all_urls>` host permissions) for e-commerce return & dispute triage.

> Need hosted single-use **5-second live-camera nonce verification links**, zero-install buyer capture (no `<input type="file">`), SHA-256 sealed Dispute Evidence PDFs, and multi-platform seller tracking?
> Launch **[ClaimProof Live](https://liebreichsoftware.com/tools/claimproof-live/)** (`€19` 10-Case Pack / `€29/mo` Unlimited Seller Shield).

---

## Honest Disclosure (Read First)

Etsy, eBay, Airbnb, Shopify helpdesks, and messaging apps commonly **strip EXIF/C2PA metadata and re-encode uploaded JPEGs**. Missing metadata or re-compression artifacts alone are **NOT proof of fraud**. Treat photo signals strictly as **supplemental triage** to decide when to request a 5-second live-camera nonce video or physical return.

---

## CLI Quickstart (Python 3.10+)

```bash
# Stdlib-only magic-byte video check:
pip install .
claimproof-check video buyer_clip.webm

# With optional Pillow ELA & reference SKU diff:
pip install ".[forensics]"
claimproof-check photo claim.jpg --sku reference_box.jpg --json
```

### What `video` Checks
- Accepts camera-recorded **WebM (`EBML`)** and **MP4/MOV (`ftyp`)** clips (`4 KB` – `10 MB`).
- Rejects static **JPEG, PNG, GIF, WebP, SVG, HTML, HEIC/AVIF**, and MIME-spoofed polyglots (`image/*`, `text/*`, `application/pdf`).

### What `photo` Checks
- Scans raw header bytes for C2PA/JUMBF and common AI/editor markers (e.g., `midjourney`, `firefly`, `photoshop`, `stable diffusion`).
- With Pillow installed: EXIF presence & software tag, JPEG quality-90 Error Level Analysis (ELA) delta, and reference SKU `dHash` + RGB histogram cosine similarity.

---

## Chrome MV3 Side-Panel Source (`extension/`)

Load unpacked via `chrome://extensions` -> **Developer mode** -> **Load unpacked** -> select `extension/`.
- **`manifest_version`: `3`**
- **Minimal permissions:** `["sidePanel", "storage"]` — zero `<all_urls>` or broad `host_permissions`!
- Generates Crockford 6-character nonce codes (`ABC-234`) and polite **EN / DE** buyer reply templates locally.

---

## Live Hosted Version

- Product Page & Pricing: [liebreichsoftware.com/tools/claimproof-live/](https://liebreichsoftware.com/tools/claimproof-live/)
- Trust & Security Center: [liebreichsoftware.com/trust/](https://liebreichsoftware.com/trust/)

## License

Licensed under the [Apache License 2.0](LICENSE).
