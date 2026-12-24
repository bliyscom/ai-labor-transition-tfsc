"""
Generates the 4 remaining TFSC Editorial Manager submission PDFs:
  1. TFSC_Title_Page_with_Author_Details.pdf
  2. TFSC_Author_Biography.pdf
  3. TFSC_Cover_Letter.pdf
  4. TFSC_Highlights.pdf
"""

import os
import subprocess

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(BASE_DIR, "latex")
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

COMMON_CSS = """
  @page { size: A4; margin: 22mm 20mm; }
  body { font-family: "Georgia", "Times New Roman", serif; font-size: 10.5pt; line-height: 1.5; color: #0f172a; margin: 0; }
  h1 { font-size: 15pt; line-height: 1.25; margin: 0 0 10px 0; color: #0f172a; }
  h2 { font-size: 11.5pt; margin: 16px 0 6px 0; border-bottom: 0.7px solid #cbd5e1; padding-bottom: 2px; color: #0f172a; }
  p { margin: 0 0 9px 0; text-align: justify; }
  ul { margin: 6px 0 10px 0; padding-left: 20px; }
  li { margin-bottom: 6px; }
  .tag { font-size: 8.5pt; text-transform: uppercase; letter-spacing: 0.08em; color: #475569; border-bottom: 1.4px solid #0f172a; padding-bottom: 4px; margin-bottom: 16px; }
  .meta { font-size: 9.5pt; color: #334155; }
  a { color: #1d4ed8; text-decoration: none; }
"""

DOCS = {
    "TFSC_Title_Page_with_Author_Details": """
      <div class="tag">Technological Forecasting and Social Change &middot; Title Page</div>
      <h1>Adaptive Capacity, Fiscal Limits, and Asymmetric Spillovers in the Global AI Labor Transition: A Task-Based Model, Cross-Country Exposure Typology, and 2026&ndash;2035 Scenario Analysis</h1>
      <h2>Authors and Affiliations</h2>
      <p><strong>Babey Dimla Tonny</strong><sup>1,*</sup> &middot; ORCID: <a href="https://orcid.org/0009-0003-5461-610X">0009-0003-5461-610X</a><br/>Email: babey.di@mail.wu.ac.th</p>
      <p><strong>Krisanadej Jaroensutasinee</strong><sup>1</sup> &middot; ORCID: <a href="https://orcid.org/0000-0001-6532-8830">0000-0001-6532-8830</a></p>
      <p><strong>Mullica Jaroensutasinee</strong><sup>1</sup> &middot; ORCID: <a href="https://orcid.org/0000-0003-2309-7493">0000-0003-2309-7493</a></p>
      <p><strong>Elena B. Sparrow</strong><sup>2</sup> &middot; ORCID: <a href="https://orcid.org/0000-0003-1864-6494">0000-0003-1864-6494</a></p>
      <p class="meta"><sup>1</sup> Center of Excellence for Ecoinformatics, School of Science, Walailak University, 222 Thaiburi, Thasala District, Nakhon Si Thammarat 80160, Thailand.<br/>
      <sup>2</sup> University of Alaska Fairbanks, Fairbanks, AK 99775, USA.<br/>
      <sup>*</sup> <strong>Corresponding author:</strong> Babey Dimla Tonny, Center of Excellence for Ecoinformatics, School of Science, Walailak University, 222 Thaiburi, Thasala District, Nakhon Si Thammarat 80160, Thailand. Email: babey.di@mail.wu.ac.th</p>
      <h2>CRediT Authorship Contribution Statement</h2>
      <p><strong>Babey Dimla Tonny:</strong> Conceptualization, Methodology, Formal analysis, Software, Data curation, Investigation, Visualization, Writing &ndash; original draft, Writing &ndash; review &amp; editing. <strong>Krisanadej Jaroensutasinee:</strong> Supervision, Conceptualization, Methodology, Validation, Writing &ndash; review &amp; editing. <strong>Mullica Jaroensutasinee:</strong> Supervision, Validation, Resources, Writing &ndash; review &amp; editing. <strong>Elena B. Sparrow:</strong> Conceptualization, Validation, Writing &ndash; review &amp; editing.</p>
      <h2>Declaration of Competing Interest</h2>
      <p>The authors declare that they have no known competing financial interests or personal relationships that could have appeared to influence the work reported in this paper.</p>
      <h2>Funding</h2>
      <p>This research did not receive any specific grant from funding agencies in the public, commercial, or not-for-profit sectors.</p>
      <h2>Data Availability Statement</h2>
      <p>All empirical datasets analyzed in this study are derived from publicly available international repositories: the World Bank World Development Indicators (WDI) API v2, the International Labour Organization (ILOSTAT) occupational employment database (EMP_TEMP_SEX_OCU_NB_A), the ILO&ndash;World Bank 2025 Generative AI ISCO-08 occupational exposure dataset (pgmyrek/2025_GenAI_scores_ISCO08), and the International Monetary Fund (IMF) AI Preparedness Index (AIPI). Complete Python scripts for data retrieval, harmonization, simulation, econometric estimation, clustering, and figure generation are available from the corresponding author upon request and will be archived publicly upon publication.</p>
      <h2>Declaration of Generative AI and AI-Assisted Technologies in the Writing Process</h2>
      <p>During the preparation of this work, the authors used AI-assisted software tools solely to support Python script debugging and language editing. After using these tools, the authors reviewed and edited all mathematical proofs, empirical tables, code outputs, citations, and manuscript text and take full responsibility for the content of the published article.</p>
      <h2>Acknowledgements</h2>
      <p>The authors thank the open-data teams at the World Bank, International Labour Organization (ILO), and International Monetary Fund (IMF) for maintaining publicly accessible global economic and labor datasets.</p>
    """,
    "TFSC_Author_Biography": """
      <div class="tag">Technological Forecasting and Social Change &middot; Author Biographies</div>
      <h1>Author Biographies</h1>
      <p><strong>Babey Dimla Tonny</strong> holds a Master of Science in Data Science and Artificial Intelligence (GPA 4.0/4.0) from Walailak University, Thailand, and a B.Tech in Telecommunications Engineering from the University of Dschang, Cameroon. He is currently a PhD student in Data Science and Artificial Intelligence and serves as the VGOS Engineer at the School of Science, Walailak University, as well as a Telecommunications and Information Systems Engineer representing the Ministry of Posts and Telecommunications (MINPOSTEL), Cameroon. His research focuses on applied deep learning, physics-informed machine learning, AI systems for public infrastructure, and the macroeconomic and labor-market impacts of artificial intelligence.</p>
      <p><strong>Krisanadej Jaroensutasinee</strong> is an Associate Professor at the Center of Excellence for Ecoinformatics, School of Science, Walailak University, Nakhon Si Thammarat, Thailand. His research spans computational modeling, ecoinformatics, climate and environmental data science, and machine learning applications to complex societal and physical systems.</p>
      <p><strong>Mullica Jaroensutasinee</strong> is an Associate Professor at the Center of Excellence for Ecoinformatics, School of Science, Walailak University, Nakhon Si Thammarat, Thailand. Her research focuses on ecoinformatics, environmental monitoring, data-driven modeling, and interdisciplinary science education initiatives.</p>
      <p><strong>Elena B. Sparrow</strong> is a Research Professor at the University of Alaska Fairbanks, Fairbanks, AK, USA. Her work focuses on environmental science, global change education, international Earth-observation networks, and interdisciplinary research capacity building across Asia, North America, and developing regions.</p>
    """,
    "TFSC_Cover_Letter": """
      <div class="tag">Cover Letter &middot; Technological Forecasting and Social Change</div>
      <p class="meta">December 24, 2026</p>
      <p><strong>To:</strong> The Editors-in-Chief<br/>
      <em>Technological Forecasting and Social Change</em> (Elsevier)</p>
      <p><strong>Subject:</strong> Submission of Original Research Paper &ndash; &ldquo;Adaptive Capacity, Fiscal Limits, and Asymmetric Spillovers in the Global AI Labor Transition: A Task-Based Model, Cross-Country Exposure Typology, and 2026&ndash;2035 Scenario Analysis&rdquo;</p>
      <p>Dear Editors,</p>
      <p>We are pleased to submit our original research manuscript titled <em>&ldquo;Adaptive Capacity, Fiscal Limits, and Asymmetric Spillovers in the Global AI Labor Transition: A Task-Based Model, Cross-Country Exposure Typology, and 2026&ndash;2035 Scenario Analysis&rdquo;</em> for consideration as a Research Paper in <em>Technological Forecasting and Social Change</em>.</p>
      <p>This manuscript directly addresses the journal&rsquo;s core mandate bridging technological change, forecasting, and societal transformation. Rather than proposing universal prescriptions for generative AI disruption, we formalize the general-equilibrium, fiscal-capacity, and international-trade boundary conditions governing mass reskilling and universal basic income across heterogeneous economies. We pair a closed-form two-region (North&ndash;South) task-based model with original employment-weighted 2025 Generative AI exposure estimates computed across 152 countries from ILO task/occupation scores and ILOSTAT employment data, merged with World Bank development indicators (217 economies; 2016&ndash;2024 panel) and the IMF AI Preparedness Index (165 economies). Using non-tautological principal component analysis, bootstrap-validated <em>k</em>-means clustering, two-way fixed-effects panel econometrics, Monte Carlo sensitivity analysis, and 2026&ndash;2035 policy scenario simulations, we show that institutional flexibility and compute co-development substantially outperform undifferentiated reskilling and unfunded cash transfers.</p>
      <p>We confirm that this manuscript is original, has not been published previously, and is not under consideration for publication elsewhere. All authors have read and approved the final version of the manuscript, and we declare no competing financial or personal interests. We submit the manuscript under the double-anonymized review format, with author details, ORCIDs, CRediT roles, and declarations provided in the separate Title Page file. All references include verified DOIs or official persistent links, and all Python scripts and public data sources are documented for reproducibility.</p>
      <p>Thank you for your time and consideration. We look forward to the opportunity to have our work reviewed by <em>Technological Forecasting and Social Change</em>.</p>
      <p>Sincerely,</p>
      <p><strong>Babey Dimla Tonny</strong> (Corresponding Author, on behalf of all authors)<br/>
      Center of Excellence for Ecoinformatics, School of Science, Walailak University<br/>
      222 Thaiburi, Thasala District, Nakhon Si Thammarat 80160, Thailand<br/>
      Email: babey.di@mail.wu.ac.th</p>
    """,
    "TFSC_Highlights": """
      <div class="tag">Technological Forecasting and Social Change &middot; Research Highlights</div>
      <h1>Highlights</h1>
      <ul>
        <li>GenAI exposure is quantified across 152 countries via ILOSTAT and ISCO-08 data.</li>
        <li>Closed-form task model links crowding, reinstatement, and transfer inflation.</li>
        <li>Two-way FE panel links tax capacity and growth to lower CPI inflation (<em>p</em>&lt;0.03).</li>
        <li>Bootstrap-validated clustering uncovers four stable AI transition regimes.</li>
        <li>2026&ndash;2035 scenarios favor compute and task creation over unfunded cash transfers.</li>
      </ul>
    """,
}

for name, body in DOCS.items():
    html_p = os.path.join(OUT_DIR, f"{name}.html")
    pdf_p = os.path.join(OUT_DIR, f"{name}.pdf")
    with open(html_p, "w", encoding="utf-8") as f:
        f.write(f"<!DOCTYPE html><html><head><meta charset='utf-8'/><style>{COMMON_CSS}</style></head><body>{body}</body></html>")
    url = "file:///" + html_p.replace("\\", "/")
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", f"--print-to-pdf={pdf_p}", url], check=True)
    print(f"OK: {pdf_p} ({os.path.getsize(pdf_p):,} bytes)")
