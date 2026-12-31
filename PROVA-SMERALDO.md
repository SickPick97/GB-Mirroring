# Avvio (programma GBA 0.17.0, pacchetto 0.18.0)

[English quick start](docs/QUICKSTART.en.md). Pacchetto pronto, senza compilazione.

**Pico: una volta sola, metti il firmware 0.8.1.** Tieni premuto BOOTSEL mentre colleghi l USB e copia `dist/gbmirroring-unified-v0.8.1.uf2` sull unita `RPI-RP2`. Serve perche il PC possa rispondere al GBA: senza, il programma 0.17.0 non si sincronizza. Se e gia installato non rifare nulla. Se preferisci non toccare il Pico (0.7.0), all avvio scegli **S**.

All avvio: **INVIO** carica il programma nuovo 0.17.0; **S** quello stabile 0.13.0; **P** il precedente 0.16.0, con lo stesso Pico e la stessa pagina. Se la 0.17.0 dovesse dare problemi, spegni il GBA, riavvia il BAT e scegli S: non serve cambiare cartella ne firmware.

**Provata sulla console il 2026-12-30:** 58 minuti di gioco senza un frame mancante, a velocita piena. Il pulsante **Scarica log** crea un unico file da inviarmi. **Salvataggio:** il residente non legge ne scrive la memoria di salvataggio; il test in emulazione scrive un salvataggio identico. Per sicurezza tieni comunque una copia del tuo `.sav`.

## Prima volta: copia della cartuccia

1. Estrai tutto il pacchetto 0.18.0 in una nuova cartella scrivibile (la copia della cartuccia gia fatta si puo riusare: copia la cartella `runtime/cache` dal pacchetto precedente). Chiudi il vecchio BAT e la vecchia pagina.
2. Spegni il GBA, togli la cartuccia e riaccendilo. Apri **14-AVVIA-SMERALDO.bat** e premi **INVIO**. Non scegliere R.
3. Sul GBA inserisci Smeraldo italiano originale e premi **A** (non START). Compare una barra di avanzamento; il PC scrive la percentuale.
4. Quando il PC scrive `Cache ROM salvata`, chiudi il BAT. Il file e in `runtime/cache/` e non viene mai inserito nella repository. Spegni e riaccendi il GBA senza cartuccia.

Se la copia si interrompe o la ROM non viene riconosciuta, cancella `runtime/cache` e ripeti. Sono accettate solo cartucce italiane BPEI revisione 0.

## Avvio normale

1. Con il GBA acceso senza cartuccia, apri **14-AVVIA-SMERALDO.bat** e premi **INVIO** per caricare il residente 0.17.0 (oppure **S** per lo stabile 0.13.0). Mantieni cavo e selettore attuali.
2. Quando richiesto sul GBA, inserisci la cartuccia e premi **START**. Entra nella partita.
3. Quando il PC indica PRONTO, premi **SELECT + L + R** sul GBA. Il visualizzatore si apre su http://127.0.0.1:8765. **Il gioco si ferma una volta per uno-due secondi**: il PC sta allineando la sua copia della partita. Poi riparte da solo e l immagine compare.

## Una sola sessione

Parti da **Ceneride, fuori dal Centro Pokemon**. Prima di ogni tratto seleziona la fase nella diagnostica della pagina:

- fermo per dieci secondi;
- cammina per circa un minuto a destra e sinistra, poi in verticale; corri tenendo B;
- entra nel Centro Pokemon e cammina anche dentro;
- esci, apri e chiudi squadra, Pokedex e menu; prova una battaglia se disponibile;
- apri le informazioni di un Pokemon della squadra e scorri le pagine; affronta almeno due incontri in erba alta fino al comando LOTTA;
- salva la partita dal menu con lo streaming attivo (il test in emulazione scrive un salvataggio identico, salvo il tempo di gioco);
- controlla che gioco e audio sul GBA restino fluidi come senza streaming, in particolare **entrando negli edifici** e **nelle lotte**. SELECT + L + R mette in pausa e riprende la cattura per il confronto.

Alla fine premi **Scarica log** nella pagina: il browser scarica un unico file `log-<data-ora>.zip` (una copia resta in `dist/emerald-reports/<data-ora>`). Inviami quel solo file; non serve raccogliere cartelle. Puoi premerlo anche subito dopo un problema (per esempio dopo la battaglia), poi continuare. **Termina e salva rapporto** crea lo stesso zip in automatico. Il rapporto conta per ogni frame quanti blocchi e byte arrivano da mappe, palette, oggetti e copie dalla ROM, e quanti blocchi erano ancora in coda.

STREAM conta i tick ricevuti; NEL BROWSER conta le immagini presentate, senza contare il refresh della stessa immagine. IMMAGINI CAMBIATE esclude i frame visivamente identici. Le finestre sono di cinque secondi. Osserva anche a occhio: la fluidita percepita del movimento e il punto piu importante.

## Ripresa e OBS

R riprende il residente gia caricato nella stessa sessione della console (il PC ricorda quale programma ha caricato per ultimo). B carica la baseline 0.11.0 dopo spegnimento e riavvio senza cartuccia (non richiede la copia della cartuccia). Ripristina immagine richiede un riferimento completo mantenendo cavo e firmware.

Per OBS: sorgente Browser `http://127.0.0.1:8765/?clean=1`, dimensioni 240 x 160 o multipli. Il BAT deve restare aperto. Il buffer del browser e circa 120 ms (210 con l audio, 200 con S e P). In OBS l audio parte da solo; `&audio=0` in fondo all indirizzo lo toglie.

## Cosa cambia e limiti

- **Il PC esegue la stessa partita.** Il GBA invia tasti, generatore casuale e orologio; il PC esegue la copia della tua cartuccia allo stesso passo e disegna ogni immagine intera: mosse, passi, menu, dissolvenze ed effetti riga per riga.
- **La console resta la verita.** Il PC confronta di continuo la propria memoria con quella del GBA e corregge le differenze.
- Se la pagina scrive "Risincronizzo", il gioco puo fermarsi per meno di un secondo e poi riparte. Se succede spesso, premi **Scarica log** e mandami il file.
- La copia sul PC non scrive salvataggi: il salvataggio e solo quello della tua cartuccia.
- **Audio:** premi **Attiva audio** nella pagina e regola il volume; la scelta resta memorizzata. Abbassa il volume del GBA, altrimenti senti il gioco due volte. Con l audio acceso la pagina e in ritardo di circa 0,2 secondi sul GBA. Se la musica non fosse quella giusta premi **Ripristina immagine**. Con S, P e B l audio non c e.
- Non usare il cavo Link per scambi o lotte durante lo streaming.
- Il pacchetto non contiene ROM o salvataggi e non richiede PROGETTO AMICO per funzionare.

Un futuro aggiornamento del Pico e consentito: il vincolo mantenuto e usare un solo firmware per multiboot e streaming durante tutta la procedura.
