# Raw Input Files and SHA-256 Checksums

To respect third-party redistribution terms, large or manually exported raw source files are not redistributed here. Place the following official files into `data/raw/` to execute the full pipeline from scratch. All processed outputs resulting from these exact snapshots are already committed in `data/processed/`.

| Filename | Source URL | Size (Bytes) | SHA-256 Checksum |
| :--- | :--- | ---: | :--- |
| `Final_Scores_ISCO08_Gmyrek_et_al_2025.xlsx` | https://github.com/pgmyrek/2025_GenAI_scores_ISCO08 (`DOI: 10.54394/HETP0387`) | 2,598,951 | `c1940b87e7293b1eb95b530b6d3da7cd806b61d217c4bff1e69372b2cff5c90a` |
| `aipidata.xlsx` | https://www.imf.org/external/datamapper/datasets/AIPI *(export Excel in browser; API blocks bots with HTTP 403)* | 29,203 | `35eb38b8b692771f2a58d3c9a8db3411365873ebc11ec2e8e8f690835f9f5f17` |
| `ilostat_emp_isco08.csv` | Downloaded automatically by `scripts/fetch_extended_data.py` (`EMP_TEMP_SEX_OCU_NB_A`, 2018–2025) | 1,703,317 | `54afe4113e84c1e02c689e753073f5168b9fbf0bc4064cf6923875f0009c817c` |
| `wb_*.csv` | Downloaded automatically by `scripts/fetch_data.py` and `scripts/fetch_extended_data.py` from https://api.worldbank.org/v2/ | Varies | Live API snapshot (2015–2025) |

*Note:* World Bank WDI and ILOSTAT live APIs revise historical observations periodically. Exact snapshot values used in the submitted manuscript are preserved in `data/processed/`.
