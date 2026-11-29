# Documentazione ufficiale sul CRA (Reg. UE 2024/2847)

Copia locale delle fonti ufficiali, scaricata automaticamente da GitHub Actions
(`docs/cra/fetch_sources.py`, elenco in `docs/cra/sources.json`, risultati in `docs/cra/sources/`).
Ogni file ha URL di origine, data di scarico e impronta SHA-256 in `sources/MANIFEST.json`.

## Regola d'uso

Per le decisioni di questo progetto contano solo queste fonti ufficiali. Le versioni `.txt` sono estrazioni
automatiche per la ricerca; per citare, fa fede il file HTML/PDF originale. Le pagine della Commissione
sono in inglese e cambiano nel tempo: rieseguire il workflow per aggiornarle.

## File

| File | Titolo | Origine | Scaricato | SHA-256 (12) | Note |
|------|--------|---------|-----------|--------------|------|
| reg-2024-2847-it.html | Regolamento (UE) 2024/2847 (Cyber Resilience Act), testo in italiano, HTML | https://publications.europa.eu/resource/celex/32024R2847 | 2026-11-29 | `c545dfacd04b` | Testo di legge completo (71 articoli, 8 allegati). Fonte principale. |
| reg-2024-2847-it.pdf | Regolamento (UE) 2024/2847 (Cyber Resilience Act), testo in italiano, PDF della Gazzetta ufficiale | - | copia prec | `7c9ae1d683e7` | Stesso regolamento, PDF di 81 pagine della Gazzetta ufficiale. Il sito risponde in modo intermittente (WAF), quindi la copia puo' mancare in una singola esecuzione. |
| delegated-2026-0881-it.html | Atto delegato (UE) 2026/881 collegato al CRA (CELEX 32026R0881), italiano, HTML | https://publications.europa.eu/resource/celex/32026R0881 | 2026-11-29 | `65e14d3deb04` | Atto delegato sul ritardo nella diffusione delle notifiche di vulnerabilita' ai CSIRT. Non riguarda le categorie di prodotto. |
| commission-guidance-2026-07-27.pdf | Orientamenti pratici della Commissione sul CRA (pubblicati il 27/07/2026), PDF dal sito della Commissione | https://ec.europa.eu/newsroom/dae/redirection/document/131455 | 2026-11-29 | `40ca76caeb01` | Orientamenti della Commissione, GU C/2026/6013 del 17/11/2026, 61 pagine, solo in inglese in questa copia. |
| commission-faq-123307.bin | FAQ della Commissione sull'attuazione del CRA, documento 123307 | https://ec.europa.eu/newsroom/dae/redirection/document/123307 | 2026-11-29 | `beb9b79ae2c7` | Conversione in Markdown delle stesse FAQ (testo fornito dalla Commissione con avviso di possibili errori di conversione). |
| commission-faq-122331.pdf | FAQ della Commissione sull'attuazione del CRA, documento 122331 | https://ec.europa.eu/newsroom/dae/redirection/document/122331 | 2026-11-29 | `43cd3da1d98a` | FAQ preliminari della Commissione, 66 pagine, in inglese. "Documento vivo", non e' la posizione ufficiale della Commissione. |
| page-cra-summary.html | Commissione: sintesi del testo legislativo del CRA | https://digital-strategy.ec.europa.eu/en/policies/cra-summary | 2026-11-29 | `1d7377b5eb42` | Pagina ufficiale della Commissione (inglese), utile come indice. |
| page-cra-manufacturers.html | Commissione: CRA, produttori | https://digital-strategy.ec.europa.eu/en/policies/cra-manufacturers | 2026-11-29 | `bbda11da710e` | Pagina ufficiale della Commissione (inglese), utile come indice. |
| page-cra-conformity-assessment.html | Commissione: CRA, valutazione della conformità | https://digital-strategy.ec.europa.eu/en/policies/cra-conformity-assessment | 2026-11-29 | `0bb26b73644b` | Pagina ufficiale della Commissione (inglese), utile come indice. |
| page-cra-msmes.html | Commissione: CRA, microimprese e PMI | https://digital-strategy.ec.europa.eu/en/policies/cra-msmes | 2026-11-29 | `4d9c7df093d5` | Pagina ufficiale della Commissione (inglese), utile come indice. |
| page-cra-standardisation.html | Commissione: CRA, normazione | https://digital-strategy.ec.europa.eu/en/policies/cra-standardisation | 2026-11-29 | `c27370536fe3` | Pagina ufficiale della Commissione (inglese), utile come indice. |
| page-cra-reporting.html | Commissione: CRA, obblighi di segnalazione | https://digital-strategy.ec.europa.eu/en/policies/cra-reporting | 2026-11-29 | `d5cbacfd5df9` | Pagina ufficiale della Commissione (inglese), utile come indice. |
| page-cra-member-states.html | Commissione: CRA, Stati membri e vigilanza del mercato | https://digital-strategy.ec.europa.eu/en/policies/cra-member-states | 2026-11-29 | `e4d8d29791e6` | Pagina ufficiale della Commissione (inglese), utile come indice. |
| page-cra-implementation.html | Commissione: CRA, pagina sull'attuazione | https://digital-strategy.ec.europa.eu/en/factpages/cyber-resilience-act-implementation | 2026-11-29 | `aa7c666722c7` | Pagina ufficiale della Commissione (inglese), utile come indice. |
| impl-2025-2392-it.html | Regolamento di esecuzione (UE) 2025/2392 sulla descrizione tecnica delle categorie di prodotti importanti e critici (CELEX 32025R2392), italiano, HTML | https://publications.europa.eu/resource/celex/32025R2392 | 2026-11-29 | `8fd0eb3f7eee` | Descrizione tecnica delle categorie degli Allegati III e IV (chiave per capire se un prodotto e' "importante" o "critico"). |

## Verifiche fatte sulla copia del regolamento

- 71 articoli e 8 allegati presenti nell'HTML; 71 articoli nel PDF (81 pagine). Dall'HTML risultano, tra gli altri, art. 13 (obblighi dei fabbricanti), 14 (segnalazione), 18 (mandatari), 19 (importatori), 20 (distributori), 21 (quando gli obblighi dei fabbricanti passano a importatori e distributori), 32 (procedure di valutazione).
- Il PDF e l'HTML hanno lo stesso numero di articoli; non e' stato fatto un confronto parola per parola.

## Mancano ancora

- Autorita' italiana di vigilanza e recepimento nazionale (ACN o altra), con documenti ufficiali italiani.
- Stato delle norme armonizzate CEN/CENELEC e delle specifiche comuni.
- Versioni in italiano degli orientamenti e delle FAQ, se esistono.
- Siti del Registro Imprese sui dati e sui costi (non fanno parte del CRA).
