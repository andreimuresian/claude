# Risposte alla checklist CRA (gruppi A-D)

Fonti: solo testi ufficiali in `docs/cra/sources/` (Reg. UE 2024/2847 "CRA", Reg. di esecuzione UE 2025/2392, Orientamenti Commissione C/2026/6013, FAQ Commissione, pagine CRA della Commissione). Le righe indicate sono quelle di `reg-2024-2847-it.txt`.

Stato: **[TESTO]** = confermato dal testo; **[GUIDA]** = confermato da guida/FAQ della Commissione; **[INTERVISTE]** = il testo non risponde; **[APERTO]** = non ancora verificato.

## A. Chi è il cliente giusto

**A1. Operatori con obblighi [TESTO]**
- Fabbricante: art. 13 (progettazione, valutazione dei rischi, SBOM, supporto, aggiornamenti) e art. 14 (segnalazioni 24 h / 72 h / 14 giorni).
- Mandatario: art. 18. Non può assumere gli obblighi di art. 13 par. 1-11, par. 12 primo comma e par. 14 (art. 18 par. 2): **il lavoro tecnico resta al fabbricante**.
- Importatore: art. 19. Verifica che il fabbricante abbia fatto la valutazione, la documentazione tecnica, marcatura CE, dichiarazione UE (par. 2); conserva la dichiarazione 10 anni (par. 6). Non scrive il firmware.
- Distributore: art. 20. Controlli formali (marcatura CE, documenti).
- Conseguenza: chi **produce e aggiorna** il firmware è il fabbricante. Importatori e distributori comprano conformità, non la costruiscono.

**A2. Chi controlla il processo di aggiornamento [TESTO]**
- Allegato I Parte II: SBOM (punto 1), correzione tempestiva con aggiornamenti di sicurezza (2), divulgazione coordinata (5), distribuzione sicura degli aggiornamenti, anche automatica (7), aggiornamenti gratuiti con avvisi (8).
- Sono "processi messi in atto dal fabbricante": solo il fabbricante (o chi ne assume il ruolo) li può realizzare.

**A3. Quando importatore/distributore diventa fabbricante [TESTO]**
- Art. 21: se immette sul mercato con **proprio nome o marchio**, o apporta una **modifica sostanziale**, ha gli obblighi di art. 13 e 14.
- Art. 22: chiunque faccia una modifica sostanziale e metta a disposizione il prodotto è fabbricante (per la parte modificata, o per l'intero se incide sulla sicurezza complessiva).
- Art. 3: il marchio proprio con produzione esterna (ODM) fa comunque di te il fabbricante.
- Cliente reale: l'italiano che rimarchia hardware di terzi. Esempio: un'azienda che compra un gateway generico e lo vende col proprio logo.

**A4. Fabbricante extra-UE [TESTO]**
- Non esiste un obbligo di mandatario: l'art. 18 dice che il fabbricante "può" nominarlo.
- Se non c'è un importatore con marchio estero, l'obbligo di verifica ricade sull'importatore (art. 19), che è un soggetto stabilito nell'UE.
- Chi paga: il fabbricante estero non è raggiungibile in pratica; il costo ricade sull'importatore, che può rifiutarsi di importare (art. 19 par. 3). **[INTERVISTE]** per capire se gli importatori comprano consulenza o scaricano sul fornitore.

**A5. Fabbricanti lombardi in ritardo [INTERVISTE]**
- Nessun dato ufficiale. Il testo dice solo quando scattano gli obblighi (vedi D1).

## B. Classe di rischio

**B1. Allegati III e IV [TESTO]**
- Art. 7 par. 1: conta la **funzionalità principale** del prodotto. Integrare un componente importante non rende importante il prodotto che lo contiene.
- Allegato III Classe I (19 voci): gestione identità/accessi, browser, password manager, antimalware, VPN, gestione di rete, SIEM, boot manager, PKI, interfacce di rete, sistemi operativi, router/modem/switch, microprocessori e microcontrollori con funzioni di sicurezza, ASIC/FPGA con sicurezza, assistenti virtuali, prodotti smart home con funzioni di sicurezza (serrature, telecamere, allarmi), giocattoli connessi, indossabili.
- Classe II: ipervisori e container runtime, firewall e IDS/IPS, microprocessori e microcontrollori a prova di manomissione.
- Allegato IV (critici): hardware con cassette di sicurezza, gateway per contatori intelligenti, smart card ed elementi sicuri.
- **Macchine utensili, centri di lavoro, PLC e controllori industriali non compaiono nell'elenco** [TESTO]. Fanno eccezione prodotti la cui funzione principale è di rete (switch, router, gateway di sicurezza industriali).
- Conclusione: una macchina utensile è in genere **categoria standard** (autovalutazione). Verifica caso per caso contro il Reg. 2025/2392.

**B2. Procedure per classe [TESTO]** (art. 32, allegato VIII)
- Standard: modulo A, controllo interno (art. 32 par. 1 lett. a).
- Classe I: modulo A solo se si applicano norme armonizzate, specifiche comuni o certificazione; altrimenti modulo B+C o H (par. 2).
- Classe II: modulo B+C, H o certificazione (par. 3).
- Critici: certificazione europea, se prevista da atto delegato (art. 8), altrimenti le procedure di classe II (par. 4).

**B3. Macchina con componente importante [TESTO + GUIDA]**
- Art. 7 par. 1 seconda frase: il prodotto che integra un componente di Allegato III non cambia classe per questo.
- Il Reg. 2025/2392 (considerando) precisa che un prodotto capace di svolgere funzioni di una categoria ma con funzione principale diversa non rientra nella categoria.
- Il microcontrollore stesso, se venduto come prodotto, può essere di Classe I/II: riguarda il produttore del chip, non il costruttore della macchina.

**B4. Norme armonizzate [GUIDA, parziale]**
- Richiesta di normazione M/606: 41 norme, orizzontali e verticali; il 10 novembre 2026 la scadenza di tutte le verticali e di alcune orizzontali è stata prorogata di 3 mesi (pagina Commissione "Standardisation").
- Stato di pubblicazione in Gazzetta Ufficiale / CEN-CENELEC: **[APERTO]**. Per i prodotti standard non blocca nulla, perché si autocertificano comunque.

**B5. Ruolo del consulente [TESTO]**
- Il fabbricante effettua e firma la valutazione e la dichiarazione UE (art. 13, art. 28, art. 32 par. 1). Il consulente prepara, non certifica.
- L'ente notificato serve solo per B+C, H di Classe I/II e certificazioni (art. 32 par. 2-4). Un consulente non deve esserlo.
- Limiti italiani su cosa un consulente possa firmare: **[APERTO]** (normativa nazionale).

## C. Firmware o software in generale

**C1. Perimetro [TESTO]**
- Art. 2 par. 1: prodotti con elementi digitali la cui finalità o uso prevedibile include una connessione dati diretta o indiretta a un dispositivo o a una rete. Comprende hardware, software e loro componenti.
- Una macchina senza alcuna connessione prevedibile è fuori. La realtà industriale (IoT, teleassistenza) la porta quasi sempre dentro.

**C2. Requisiti sugli aggiornamenti [TESTO]**
- Allegato I Parte II punti 1-8 (vedi A2).
- Art. 13: periodo di supporto di almeno 5 anni salvo vita attesa più breve, aggiornamenti conservati almeno 10 anni, SBOM, politica di divulgazione coordinata, un punto di contatto.
- Il servizio vendibile: impostare la pipeline (build firmato, distribuzione OTA sicura, SBOM, processo di triage vulnerabilità, segnalazione ex art. 14).

**C3. SaaS e cloud [TESTO]**
- Il CRA copre le "soluzioni di elaborazione dati da remoto" **legate al prodotto** (considerando e art. 3). Il SaaS autonomo non è coperto (NIS2).
- Esempio ufficiale: il back-end cloud di un macchinario industriale rientra nel prodotto (Orientamenti, Esempio 55).
- Quindi il mercato è **prodotti con hardware connesso e software**, non il software in generale.

**C4. Esclusioni e Regolamento macchine [TESTO + GUIDA]**
- Art. 2 par. 2-4: esclusi dispositivi medici (2017/745, 2017/746), veicoli (2019/2144), prodotti certificati aviazione (2018/1139), equipaggiamento marittimo (2014/90/UE). Le macchine **non** sono escluse.
- FAQ 2.4: i prodotti che sono sia macchine (Reg. 2023/1230, applicabile dal 20 gennaio 2027) sia prodotti con elementi digitali devono rispettare **entrambi**. Il rispetto di uno non sostituisce l'altro, ma può facilitare l'altro (sezioni 1.1.9 e 1.2.1 dell'Allegato III del Reg. macchine).
- Orientamenti punti 255-257: i certificati rilasciati secondo il Reg. macchine restano validi per i rischi coperti fino all'11 giugno 2028 (art. 69 par. 1); i rischi ulteriori vanno gestiti con il CRA.
- Per il cliente: un costruttore di macchine ha **due** adempimenti in parallelo da gennaio 2027 e dicembre 2027. Più urgenza, più bisogno di aiuto.

## D. Scadenze e urgenza

**D1. Date [TESTO]** (art. 71 par. 2)
- 11 giugno 2026: capo IV sugli organismi notificati.
- 11 settembre 2026: art. 14, segnalazione di vulnerabilità sfruttate e incidenti. **Già in vigore** (oggi 29 novembre 2026).
- 11 dicembre 2027: tutto il resto.

**D2. Prodotti già in commercio [TESTO]** (art. 69)
- Par. 2: prodotti immessi prima dell'11 dicembre 2027 soggetti al CRA solo se subiscono una modifica sostanziale dopo quella data.
- Par. 3, in deroga: **art. 14 si applica a tutti i prodotti già sul mercato**. Chi ha macchine installate con firmware connesso deve già segnalare le vulnerabilità sfruttate, senza avere la documentazione CRA. È il punto di urgenza più concreto.
- Vita lunga delle macchine: il parco installato vecchio è escluso dall'obbligo di aggiornare, non da quello di segnalare.

**D3. Sanzioni [TESTO]** (art. 64)
- Violazione di Allegato I, art. 13, art. 14: fino a 15 milioni di € o 2,5 % del fatturato mondiale (par. 2).
- Obblighi di art. 18-23 (operatori), 28, 30, 31, 32: fino a 10 milioni o 2 % (par. 3).
- Informazioni false alle autorità: fino a 5 milioni o 1 % (par. 4).
- Gli Stati membri fissano le norme nazionali (par. 1); l'importo si adegua alle circostanze (par. 5). Per le PMI il tetto reale è molto più basso, ma la leva commerciale esiste.

## Effetto sulla scelta ATECO (sintesi provvisoria)

1. Cliente primario: **fabbricanti** (gruppo 28 e affini), perché sono loro a dover costruire la pipeline di aggiornamento (A1, A2).
2. Cliente secondario: **brand owner/importatori con marchio proprio** (A3). Richiederebbe codici del commercio (46), da decidere dopo le interviste.
3. Prodotti in categoria **standard** (B1) con autovalutazione (B2): il fabbricante deve fare tutto da solo, quindi cerca aiuto.
4. Perimetro: **hardware connesso con firmware e software**, non software in generale (C1, C3).
5. Urgenza: art. 14 già attivo, anche per prodotti vecchi (D2); Reg. macchine dal 20 gennaio 2027 (C4).

## E. Autorità e vigilanza in Italia

Fonte ufficiale: comunicato stampa del Consiglio dei ministri n. 191, 2 ottobre 2026 (governo.it, sezione "Cibersicurezza dei prodotti digitali"). Stato: **schema di decreto legislativo in esame preliminare**, non ancora legge. All'esame delle Commissioni parlamentari (bollettino Camera del 28 ottobre e convocazione del 5 novembre 2026). Delega: legge di delegazione europea 2025 (art. 10 del testo in esame). Testo definitivo **[APERTO]**.

- **ACN** è autorità di notifica degli organismi di valutazione della conformità (valutazione e controllo affidati all'ente di accreditamento, cioè Accredia) e **autorità di vigilanza del mercato**; può avvalersi della Guardia di finanza.
- Altre autorità nei propri ambiti: autorità IA per i prodotti che sono anche sistemi IA ad alto rischio; Banca d'Italia, CONSOB, IVASS per i soggetti finanziari vigilati; Garante privacy per i suoi profili.
- Sanzioni: applicate da ciascuna autorità con le proprie procedure. Reclami dei consumatori e segnalazioni al CSIRT Italia.
- **Per le micro, piccole e medie imprese e le start-up:** canale di consulenza dedicato (definito da ACN e MIMIT), tariffe proporzionate per la valutazione della conformità e una sandbox (Sandbox-CRA) sotto la supervisione di ACN.
- Lo stesso Consiglio ha approvato in esame preliminare il decreto sul **Regolamento macchine** (UE) 2023/1230: vigilanza al MIMIT e al Ministero del lavoro, con possibile ricorso a INL, INAIL e altri enti anche per macchine con requisiti di cybersicurezza; sanzioni irrogate dalle Camere di commercio.
- Effetto sul progetto: i fabbricanti hanno un interlocutore pubblico unico (ACN) e ricevono già assistenza pubblica di base. Il consulente privato non compete sulla consulenza generale, ma sul lavoro tecnico (pipeline, SBOM, processi), che lo Stato non fa.
- ACN coordina il progetto europeo **SECURE** (cofinanziamento al 50 % dei costi ammissibili per PMI, finalizzato alla conformità CRA; seconda call da 11,5 milioni dal 1 ottobre, fonte: sito ACN). Condizioni, periodo e se i costi di consulenti esterni siano ammissibili: **[APERTO]**, da leggere sul bando.

## B4 (aggiornamento). Norme armonizzate

- Nella ricerca su EUR-Lex non risulta una decisione di esecuzione che pubblichi riferimenti di norme armonizzate CRA nella Gazzetta ufficiale. Le decisioni trovate riguardano altri regolamenti (IA, DPI, passaporto digitale, RED).
- La pagina della Commissione indica norme in sviluppo (richiesta M/606) con scadenze prorogate il 10 novembre 2026. Quindi **[stato: non ancora citate, da riconfermare]**.
- Conseguenza: i prodotti di Classe I non possono ancora autocertificarsi tramite norme armonizzate (art. 32 par. 2). Per la categoria standard non cambia nulla.

## F. Cosa può vendere l'utente (proposta, derivata da A-E)

Stato: **[PROPOSTA]**, non è un dato ufficiale. Si basa sul fatto che il fabbricante firma e porta la responsabilità (art. 13, 28, 32) e che il consulente non è organismo notificato (B5).
- Si può vendere: analisi delle lacune rispetto all'Allegato I; processo di gestione delle vulnerabilità e politica di divulgazione coordinata (Allegato I Parte II p. 5-6); processo SBOM; progetto della pipeline di aggiornamento sicuro (p. 7-8); preparazione del flusso di segnalazione ex art. 14 (24 h/72 h/14 giorni); bozza della documentazione tecnica (art. 31, Allegato VII) per la parte software.
- Non si può vendere: firma della dichiarazione UE, "certificazione CRA", attività da organismo notificato.
- Competenze: l'utente non ha credenziali firmware. Perimetro onesto all'inizio = processo e pipeline (build firmato, SBOM, triage CVE, procedure), con partner per l'implementazione embedded. Da verificare con interviste cosa i fabbricanti comprano davvero.

## G. Vincoli personali, legali e fiscali

Fonti ufficiali dove possibile. **Non è consulenza legale/fiscale**: va confermato con il contratto e con un commercialista.

**G1. Lavoro dipendente e seconda attività**
- Art. 2105 c.c.: il lavoratore non deve trattare affari in concorrenza con il datore né divulgare notizie sull'organizzazione e sui metodi di produzione.
- D.lgs. 104/2022 art. 8 (Normattiva): il datore non può vietare altra attività fuori dall'orario concordato, salvo l'obbligo ex art. 2105; sono previste eccezioni per conflitto di interessi.
- Da leggere nel contratto: clausole di esclusiva, di non concorrenza, obbligo di comunicazione di incarichi esterni, CCNL applicato, proprietà intellettuale. **[APERTO: dipende dal tuo contratto e dal settore del datore]**.
- Rischio specifico: se il datore (o suoi clienti) sono fabbricanti di apparati connessi, offrire consulenza CRA a loro concorrenti o clienti può essere letto come concorrenza o conflitto.

**G2. Regime fiscale**
- Forfetario: ricavi/compensi fino a 85.000 € (Agenzia delle Entrate, scheda "Regime forfetario").
- Causa ostativa: attività prevalentemente verso datori di lavoro con cui c'è o c'è stato un rapporto di lavoro nei due anni precedenti (Agenzia Entrate, risposta a interpello n. 103/2020, art. 1 c. 57 lett. d-bis L. 190/2014). Quindi **non fatturare al tuo datore di lavoro**.
- Soglia di 30.000 € di reddito da lavoro dipendente: compare solo nella scheda archiviata. **[DA VERIFICARE se ancora in vigore]**. Il tuo reddito è circa 35.000 €.
- Aliquote e requisiti 2027 (agevolazione 5 % per i primi anni): **[DA VERIFICARE]** sulla scheda corrente.

**G3. Previdenza**
- Consulenti con partita IVA senza cassa propria: iscrizione alla Gestione Separata INPS (guida INPS). Aliquote 2026 nella circolare INPS n. 8 del 3 febbraio 2026. Se l'ATECO scelto porta invece a Commercianti, cambia: **[DA VERIFICARE]**.

**G4. Tempo**: il lavoro full time lascia poche ore. Da stimare con il numero di clienti raggiungibili.

## Da fare ancora

- H: ATECO e costi (dipende da F e dalla decisione 28.4 vs gruppo 28).
- G1: lettura del tuo contratto (lo fai tu, io non lo vedo).
- Verifiche fiscali di G2/G3 sulle schede correnti.
- B5, A4, A5, bando SECURE (come sopra).
