# Checklist di ricerca CRA: cosa chiarire prima di scaricare i codici ATECO

Stato: bozza del 29/11/2026. Le righe marcate **[APERTO]** non sono ancora risolte. Le righe marcate **[DA VERIFICARE]** sono mie ipotesi o ricordi, da confermare sul testo ufficiale prima di usarle.

## 1. Obiettivo

Scegliere quali imprese (tipo, nicchia, dimensione) contattare per offrire assistenza tecnica sulla conformità al Cyber Resilience Act (Reg. UE 2024/2847), limitatamente alla pipeline di aggiornamento firmware/software, in modo da massimizzare la probabilità di trovare clienti paganti. L'acquisto degli elenchi ATECO dal Registro Imprese è un passo a valle di questa scelta.

## 2. Profilo dell'utente (vincoli della risposta)

| # | Fatto | Conseguenza per la scelta |
|---|-------|---------------------------|
| 1 | Da inizio 2027 vuole aprire partita IVA/impresa **continuando il lavoro dipendente a tempo pieno**. | Tempo limitato (sere/fine settimana): servono pochi clienti, progetti circoscritti, lavoro remoto. Vedi sezione 5, punto G. |
| 2 | Capitale iniziale molto basso. | Servizio basato su software e competenze, senza investimenti in laboratori o certificazioni accreditate. |
| 3 | Nessuna esperienza imprenditoriale. | Offerta semplice, prezzo fisso per pilota, nessun personale. |
| 4 | Ingegnere delle telecomunicazioni, nessuna credenziale firmware/sicurezza embedded. | Imparare in parallelo (scheda ESP32/STM32); evitare promesse che richiedono certificazioni che non ha. |
| 5 | Italiano, residente a Milano. | Clienti raggiungibili in giornata in Lombardia, comunicazione in italiano. |
| 6 | Usa Claude Code Pro per scrivere il codice di aggiornamento. | Il codice è uno strumento, la responsabilità professionale resta sua. |
| 7 | Obiettivo a lungo termine: passare a un'attività imprenditoriale a tempo pieno. | Il primo servizio deve poter diventare ripetibile e scalabile. |

## 3. Criteri che deve soddisfare la risposta

1. **Fondata su fonti ufficiali** (sezione 6), non su blog o siti commerciali. I blog si usano solo come indicazione di dove cercare, mai come prova.
2. **Compatibile con il profilo** della sezione 2: capitale, tempo, località, competenze.
3. **Allineata alla categoria di prodotto** adatta alle competenze dell'utente (telecomunicazioni, sistemi embedded connessi).
4. **Orientata alle imprese con più urgenza e bisogno di aiuto esterno**, cioè quelle con obblighi concreti, scadenze vicine e poca competenza interna.

## 4. Decisioni già prese o stato dei fatti

| Tema | Stato |
|------|-------|
| Compratore: il **fabbricante** controlla il firmware, l'importatore no. | Preso in esame nelle conversazioni precedenti, **[DA VERIFICARE]** sul testo (obblighi di fabbricante, importatore, distributore, mandatario). |
| Macchinari connessi lombardi come mercato principale. | Ipotesi di lavoro, dati UCIMU: 142 soci lombardi, 73 costruttori di macchine, centri di lavoro primi nel punteggio oggettivo. |
| Elenco ATECO: solo 28.4 (macchine utensili) oppure tutto il gruppo 28? | **[APERTO]** |
| Tipo di elenco: Indirizzi (0,02 € a posizione) oppure Esteso (0,12 € a posizione, con numero addetti)? | **[APERTO]** |

## 5. Domande da chiarire

Per ogni domanda: perché conta, dove cercare la risposta ufficiale, effetto sulla scelta dell'elenco ATECO.

### A. Chi è il cliente giusto

A1. **Quali operatori hanno obblighi in carne e ossa nel CRA** (fabbricante, importatore, distributore, mandatario, fabbricante extra-UE)?
- Perché conta: decide se vendere a fabbricanti lombardi, a importatori italiani o a aziende estere.
- Fonte: testo del regolamento, capo sugli obblighi degli operatori economici **[DA VERIFICARE: numeri degli articoli]**.
- Effetto sull'elenco: ATECO delle imprese di produzione (gruppo 28) oppure del commercio all'ingrosso (gruppo 46).

A2. **Chi controlla davvero il firmware e il processo di aggiornamento?** Gli obblighi sugli aggiornamenti ricadono su chi può modificare il prodotto.
- Fonte: Allegato I, parte I e parte II (gestione delle vulnerabilità).

A3. **Quando un importatore o distributore diventa "fabbricante"** ai fini del CRA (per esempio rimarchiando un prodotto)?
- Fonte: testo del regolamento **[DA VERIFICARE]**.
- Effetto: un importatore che vende con marchio proprio può essere un cliente reale.

A4. **Un fabbricante extra-UE (per esempio cinese) può vendere in Italia solo tramite un mandatario/importatore?** Come si trova e chi lo paga?
- Effetto: se ci sono mandatari, potrebbero essere clienti, ma sono pochi e difficili da raggiungere da remoto.

A5. **I fabbricanti lombardi sono davvero obbligati e in ritardo?** Quanti hanno già un responsabile CRA o un fornitore?
- Fonte ufficiale: non esiste un dato; si ricava con le interviste. Segnali ufficiali: eventi associativi (UCIMU) e comunicazioni delle autorità.

### B. Classe di rischio

B1. **Quali categorie sono nell'Allegato III (importanti, Classe I e II) e nell'Allegato IV (critici)?** Una macchina utensile o un centro di lavoro rientrano nella categoria standard?
- Fonte: Allegati III e IV, più il regolamento di esecuzione della Commissione che descrive le categorie.
- Effetto: se i prodotti sono standard, il fabbricante si autocertifica e ha più bisogno di aiuto esterno.

B2. **Quali procedure di valutazione ammette ogni classe** (autovalutazione, norme armonizzate, esame UE del tipo, certificazione)?
- Fonte: Allegato VIII e articoli sulla valutazione di conformità.

B3. **Una macchina che contiene un componente importante o critico** (per esempio un microcontrollore o un firewall) cambia classe?
- Fonte: testo e regolamento di esecuzione **[DA VERIFICARE]**.

B4. **Le norme armonizzate esistono già?** Senza di esse, la Classe I non può autocertificarsi.
- Fonte: Gazzetta ufficiale UE, CEN/CENELEC.

B5. **Ruolo dell'utente rispetto all'ente notificato**: un consulente non è un ente notificato e non deve diventarlo. Va verificato cosa può e non può firmare un consulente.
- Fonte: testo del regolamento e norme italiane sugli organismi di valutazione.

### C. Firmware o software in generale

C1. **Cosa è un "prodotto con elementi digitali"** (hardware con software, software autonomo, componenti)? Dove si ferma il perimetro?
- Fonte: articoli su definizioni e ambito di applicazione.

C2. **Quali requisiti dell'Allegato I riguardano gli aggiornamenti** (consegna sicura, aggiornamenti automatici di sicurezza, periodo di supporto, gestione delle vulnerabilità, SBOM)?
- Perché conta: definisce il servizio che l'utente può vendere.

C3. **Il software SaaS e i servizi cloud connessi sono coperti?** Il perimetro per i servizi "di elaborazione remota dei dati" è limitato.
- Fonte: testo del regolamento **[DA VERIFICARE]**.
- Effetto: se il software puro è ampio, il mercato è più grande; ma le competenze dell'utente sono più vicine al firmware di apparati connessi.

C4. **Quali esclusioni** (dispositivi medici, automotive, aviazione, prodotti militari)? E come si coordina con altre norme di prodotto, in particolare il nuovo regolamento macchine (UE) 2023/1230 per le macchine?
- Fonte: testo del regolamento, considerando e comunicazioni della Commissione **[DA VERIFICARE]**.

### D. Scadenze e urgenza

D1. **Date di applicazione**: segnalazione di vulnerabilità e incidenti (dall'11 settembre 2026, già in vigore), obblighi completi dall'11 dicembre 2027.
- Fonte: testo del regolamento, disposizioni finali **[DA VERIFICARE]**.
- Effetto: stabilisce il momento in cui le imprese cercheranno aiuto e quanto tempo ha l'utente per prepararsi.

D2. **I prodotti già in commercio prima della scadenza sono coperti?** Le regole di transizione contano per i macchinari a lunga vita.
- Fonte: disposizioni transitorie **[DA VERIFICARE]**.

D3. **Sanzioni** per i fabbricanti, come leva commerciale e come rischio per l'utente.

### E. Autorità e vigilanza in Italia

E1. **Chi è l'autorità di vigilanza del mercato in Italia e a chi si segnalano le vulnerabilità?** (probabilmente l'Agenzia per la Cybersicurezza Nazionale, **[DA VERIFICARE]**).
- Fonte: sito ACN, atti di recepimento italiani.

E2. **Quali materiali ufficiali italiani esistono per le imprese** (linee guida, FAQ, eventi)?
- Effetto: capire a che livello di consapevolezza sono le imprese.

### F. Che cosa può vendere l'utente

F1. **Quali attività sono lavoro di consulenza** (analisi dei requisiti, progetto della pipeline di aggiornamento, firma del firmware, SBOM, procedura di gestione delle vulnerabilità) e quali richiederebbero accreditamenti?
F2. **Quanto tempo richiede un pilota** e se si può fare in sere e fine settimana.
F3. **Responsabilità professionale**: se un prodotto è non conforme, chi risponde? È necessaria un'assicurazione?

### G. Vincoli personali, legali e fiscali (fuori dal CRA)

G1. **Contratto di lavoro attuale**: clausole di esclusiva, non concorrenza, divieto di attività esterne, obbligo di fedeltà. Fonte: il contratto stesso e il contratto collettivo applicato. Un'attività di consulenza in un settore diverso (sicurezza firmware per macchinari) potrebbe essere compatibile, ma va verificato prima di iniziare.
G2. **Regime fiscale della partita IVA** compatibile con un lavoro dipendente (regime forfettario o ordinario), soglie, contributi INPS. Fonte: Agenzia delle Entrate e INPS **[DA VERIFICARE]**.
G3. **Tempo disponibile reale** a settimana e orizzonte (inizio 2027).
G4. **Competenze da costruire**: firmware embedded, aggiornamenti sicuri (secure boot, firma), SBOM. Il piano con ESP32/STM32 resta in parallelo.

### H. Dati e costi dell'elenco ATECO (dopo i punti A-D)

H1. Quali codici ATECO 2025 corrispondono ai tipi di cliente scelti (massimo 10 per ricerca).
H2. Solo sedi legali, non unità locali; contatti presenti in meno del 10% delle imprese: i siti web vanno trovati a parte.
H3. Quanti risultati (massimo 10.000 per ricerca) e quanto costa (5 € fissi più 0,02 o 0,12 € a posizione; il preventivo è gratuito).
H4. Il numero di addetti serve a escludere imprese troppo grandi (hanno già un ufficio compliance) o troppo piccole (non pagano). Soglie da decidere con le interviste.
H5. Uso dei dati: il contratto Telemaco vieta rivendita e diffusione dei documenti estratti; l'uso interno per il contatto commerciale va confermato con i termini di Telemaco e con le norme sulla privacy per i contatti **[DA VERIFICARE]**.

## 6. Fonti ammesse e non ammesse

**Ammesse come prova:**
- EUR-Lex: regolamento (UE) 2024/2847 e atti di esecuzione/delegati collegati, Gazzetta ufficiale UE.
- Commissione europea: pagine ufficiali, FAQ e linee guida sul CRA.
- ENISA e Agenzia per la Cybersicurezza Nazionale (ACN).
- CEN/CENELEC e organismi europei di normazione per lo stato delle norme armonizzate.
- Agenzia delle Entrate, INPS, InfoCamere/Registro Imprese per gli aspetti fiscali, contributivi e sui dati delle imprese.

**Non ammesse come prova (utili solo come indicazione):** blog, studi legali, siti di fornitori di servizi, articoli giornalistici.

## 7. Algoritmo di procedura

1. **Fissare le fonti.** Scaricare il testo ufficiale del CRA e i documenti collegati, annotando versione e data di ogni documento.
2. **Rispondere ai gruppi A-D e F con citazioni** (articolo, allegato, paragrafo). Ogni risposta ha uno stato: *confermata dal testo*, *non coperta dal testo* o *richiede intervista/dato di mercato*.
3. **Primo punto di verifica**: se i prodotti candidati (macchine utensili connesse) sono nella categoria standard, vale l'ipotesi "bassa classe di rischio"; altrimenti si cambia nicchia.
4. **Secondo punto di verifica**: se il fabbricante è il soggetto con gli obblighi sugli aggiornamenti, si scelgono i fabbricanti; se importatori o mandatari risultano clienti reali, si aggiungono come segmento a parte.
5. **Valutare la compatibilità con il profilo** (sezione 2 e gruppo G), eliminando le opzioni che richiedono tempo, capitale o accreditamenti che l'utente non ha.
6. **Tradurre la scelta in codici ATECO** (gruppo H), avviare la ricerca solo per leggere numero di imprese e preventivo.
7. **Decidere l'acquisto** (tipo di elenco, numero di codici, filtri su addetti) in base al costo e al numero di imprese contattabili in modo realistico.
8. **Ritornare ai dati UCIMU** per incrociare i nomi, poi passare alle interviste con le imprese per riempire i tre punteggi soggettivi rimasti (dolore sugli aggiornamenti, competenze, fattibilità del pilota).

Ogni passo ha una regola: se un'informazione non è nel testo ufficiale e non è dimostrabile, resta *aperta* e non viene usata per decidere.
