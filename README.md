# EDA-REPOSITORY-

**ESA Anomaly Dataset — Mission 2** (Raw & Cleaned datasets for PS03: Spacecraft Anomaly Intelligence).

Because GitHub enforces a **100 MiB file limit** in regular Git commits and a **2 GiB asset limit** in GitHub Releases, both large datasets are published as split archives under **GitHub Releases** while metadata CSVs and helper scripts live directly in this repository.

## Releases

| Dataset | Release Tag | Parts | Total Size |
| :--- | :--- | ---: | ---: |
| **Raw** (`ESA-Mission2.zip`) | [`esa-mission2-raw-v1`](https://github.com/VedantBalsaraf/EDA-REPOSITORY-/releases/tag/esa-mission2-raw-v1) | 3 parts (≤ 1.5 GiB each) | 3.82 GiB (4,098,539,932 B) |
| **Cleaned** (`ESA_Mission2_Cleaned/` Parquet) | [`esa-mission2-cleaned-v1`](https://github.com/VedantBalsaraf/EDA-REPOSITORY-/releases/tag/esa-mission2-cleaned-v1) | 4 ZIP parts (≤ 1.5 GiB each) | 5.63 GiB |

## Raw Dataset (`esa-mission2-raw-v1`)

Download all 3 parts and reassemble:

- **Windows (Command Prompt):**
  ```cmd
  copy /b ESA-Mission2-raw.zip.part01+ESA-Mission2-raw.zip.part02+ESA-Mission2-raw.zip.part03 ESA-Mission2.zip
  ```
- **Linux / macOS:**
  ```bash
  cat ESA-Mission2-raw.zip.part0* > ESA-Mission2.zip
  ```
- **Expected MD5:** `bfc72012691427d9327eb41f726ce45e`
- **Extract:** Use `7z x ESA-Mission2.zip` (archive uses Deflate64 compression).

## Cleaned Dataset (`esa-mission2-cleaned-v1`)

Download all 4 parts (`ESA_Mission2_Cleaned_part01.zip` through `part04.zip`) and extract them into the **same folder** to restore:
- `ESA_Mission2_Cleaned/channel_1.parquet` … `channel_100.parquet`
- `ESA_Mission2_Cleaned/context/` (telecommands, events, annotation intervals)
- `ESA_Mission2_Cleaned/metadata/` (`channels.csv`, `anomaly_types.csv`, `labels.csv`, `quality.csv`)

## Included Metadata (Direct Browse)

Small reference CSVs are committed under [`metadata/`](./metadata/):
- `metadata/channels.csv`
- `metadata/anomaly_types.csv`
- `metadata/labels.csv`
- `metadata/quality.csv`

## Attribution

Source dataset: **ESA Anomaly Dataset** (Mission 2), European Space Agency / KP Labs / Airbus Defence and Space, **CC BY 3.0 IGO**.
Original record: [https://zenodo.org/records/15237121](https://zenodo.org/records/15237121) (`doi:10.5281/zenodo.15237121`).
