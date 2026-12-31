# GBMirroring

Pacchetto **0.18.0**: **audio** nella pagina, prodotto dalla copia del gioco sul PC (non ancora ascoltato con la console vera); programma GBA e firmware Pico sono quelli della 0.17.0. Metodo introdotto con la **0.17.0**. La console non invia piu la grafica ma quello che entra nel gioco a ogni frame (tasti, generatore casuale, orologio) e gli hash della sua memoria; il PC esegue la copia della **tua** cartuccia allo stesso passo, disegna l immagine intera, effetti riga per riga compresi, e sostituisce con i byte della console ogni pagina di memoria diversa. Programma GBA **0.17.0** predefinito; restano lo stabile **0.13.0** (S) e lo **0.16.0** (P). Serve il firmware Pico **0.8.1**. **Su un GBA SP vero (2026-12-30) ha trasmesso 58 minuti senza un frame mancante a 59,73 frame/s.**

Il precedente programma 0.16.0 annuncia i blocchi con il loro hash, cosi il PC li prende dalla grafica gia vista o dalla propria copia della cartuccia, lascia calcolare al PC le dissolvenze e trasmette nelle attese del gioco dopo una porta senza allungarle. Codice proprio [GPL-3.0](LICENSE); dipendenze e sorgenti in [THIRD_PARTY.md](THIRD_PARTY.md).

**Streaming di Pokémon Smeraldo da un GBA SP senza modifiche interne al browser del PC, attraverso Raspberry Pi Pico e porta Link.**

[English](README.md) · **Italiano** · [Avvio](PROVA-SMERALDO.md) · [Architettura](docs/ARCHITECTURE.md#italiano)

GBMirroring è un progetto sperimentale hardware/software che mostra sul PC la partita eseguita da una cartuccia reale. Il gioco gira sulla console; un piccolo programma residente esporta lo stato grafico attraverso il cavo Link, e il PC ricostruisce l'immagine per il browser locale e OBS.

**Idea e direzione del progetto: hacke e Lain. Lo sviluppo di GBMirroring è stato effettuato interamente con AI, usando GPT 6 Astra.** Assemblaggio hardware, prove, feedback e decisioni sono contributi umani. Codice e progetti preesistenti restano attribuiti ai rispettivi autori: la dichiarazione sullo sviluppo AI non si riferisce alla loro paternità.

Questa pubblicazione condivide codice funzionante, strumenti pronti e limiti misurati. **La 0.13.0 invia la grafica in coda nel tempo in cui il gioco aspetta il VBlank, non blocca mai gli interrupt del gioco e corregge una debolezza della firma dei blocchi che lasciava tile vecchi nei menu; e verificata solo con un gioco emulato e il vero codice del residente, non ancora su una console fisica.** La prova hardware 0.12.x ha mostrato camminata fluida ma glitch nei menu e fermo immagine in battaglia.

## Cosa funziona

- Streaming da cartuccia reale provato su **GBA SP e Pokémon Smeraldo italiano originale, BPEI revisione 0**.
- Adattatore **Raspberry Pi Pico RP2040** con un solo firmware per multiboot e streaming, senza cambiarlo durante la procedura.
- Applicazione portatile Windows x64 e visualizzatore web locale utilizzabile anche in OBS.
- Cache grafica, aggiornamenti differenziali, verifiche di integrità e recupero automatico. Le copie che il gioco prende dalla propria ROM vengono ripetute dal PC da un'immagine locale della tua cartuccia, creata una volta dalla console (circa tre minuti, solo alla prima volta).
- Gioco e audio sulla console rimasti fluidi nelle recenti prove hardware dell'utente. Questo non significa che il browser raggiunga lo stesso framerate.

La documentazione pubblica dà priorità all'inglese e affianca l'italiano. Alcune note storiche e i messaggi dei programmi esistenti sono ancora solo in italiano; la guida inglese spiega le richieste del launcher corrente.

## Configurazione supportata

| Componente | Configurazione attuale |
|---|---|
| Console | GBA SP; la compatibilità con altri GBA non è certificata |
| Cartuccia | Pokémon Smeraldo italiano originale, BPEI rev. 0 |
| Adattatore | Pico RP2040 sulla [scheda di agtbaskara](https://github.com/agtbaskara/game-boy-pico-link-board) |
| Cavo | Cavo GBA con nodo centrale provato; spinotto piccolo all'adattatore, grande al GBA; selettore GBA |
| PC | Windows 10/11 x64, collegamento USB dati e browser |
| Software | Residente Smeraldo 0.17.0 (0.13.0 e 0.16.0 selezionabili), firmware Pico unificato 0.8.1 |

Non servono modifiche interne alla console. Il profilo attuale usa indirizzi specifici e controlla la revisione della cartuccia. Altre lingue di Smeraldo, Rosso Fuoco/Verde Foglia, giochi GB/GBC e cartucce arbitrarie **non sono supportati da questa release**. Un adattatore o cavo diverso può avere collegamenti differenti.

## Avvio rapido

1. Scarica lo ZIP completo da **Code → Download ZIP** ed estrailo in una cartella scrivibile. Non avviare i BAT dentro lo ZIP.
2. Se il Pico non usa già il nostro firmware unificato 0.8.1, tieni premuto BOOTSEL mentre colleghi USB e copia `dist/gbmirroring-unified-v0.8.1.uf2` nella sua unità (il programma 0.17.0 richiede lo 0.8.1; con lo 0.7.0 scegli il programma stabile, S). Per questa release basta una volta.
3. **Solo la prima volta:** accendi il GBA senza cartuccia, avvia **14-AVVIA-SMERALDO.bat**, premi **INVIO**, inserisci Smeraldo italiano quando richiesto e premi **A** (non START). La console copia la cartuccia in `runtime/cache/` sul PC in circa tre minuti. Riavvia il GBA quando il PC dice che la cache è stata salvata.
4. Accendi il GBA senza cartuccia. Avvia **14-AVVIA-SMERALDO.bat** e premi **INVIO** per il multiboot.
5. Quando richiesto sulla console, inserisci Smeraldo italiano, premi **START** ed entra nella partita.
6. Quando il PC indica **PRONTO**, premi **SELECT + L + R** sul GBA. Il gioco si ferma una volta per uno-due secondi mentre il PC allinea la sua copia. Si apre **http://127.0.0.1:8765**. Lascia aperto il BAT.

Il pacchetto comprende Python portatile, librerie USB, renderer, homebrew e UF2 compilati. Non devi compilare, fornire una ROM commerciale al PC o avere la cartella privata di sviluppo.

Per OBS: sorgente Browser **http://127.0.0.1:8765/?clean=1**, 240 × 160 o multipli interi. Il browser mantiene 120 ms di buffer, circa 210 con l'audio. Premi **Attiva audio** nella pagina per sentire il gioco; in OBS parte da solo (`&audio=0` lo toglie). Abbassa il volume del GBA, altrimenti lo senti due volte.

[Guida completa, recupero e collaudo →](PROVA-SMERALDO.md)

## Come funziona

Il PC carica via multiboot un piccolo programma in RAM. Il loader verifica la cartuccia e avvia il gioco mantenendo il residente. Questo osserva registri grafici, palette, OAM e VRAM, comprime le modifiche e le invia attraverso i segnali GPIO della porta Link. Il Pico riceve le parole con PIO/DMA e le inoltra via USB CDC. Il PC verifica le transazioni, aggiorna una cache grafica e usa il renderer basato su mGBA per produrre l'immagine mostrata nel browser.

La porta Link non espone un segnale video LCD grezzo. Il PC ricostruisce le risorse esportate dalla console; non esegue una seconda copia del gioco da una ROM commerciale. Il residente invia un pacchetto per ogni frame del gioco (registri, palette, OAM, copie dalla ROM e una piccola parte di VRAM) e, mentre Smeraldo gira nel ciclo di attesa del VBlank, pacchetti con il resto dei blocchi cambiati. Lavora con gli interrupt del gioco abilitati, quindi audio, effetti per riga e transizioni non vengono mai ritardati, e si fa da parte quando il gioco e occupato (salvataggio, caricamenti). Dopo un cambio scena il PC tiene l'ultima immagine completa finche ogni blocco e verificato, invece di mescolare tile vecchi e nuovi. `SELECT + R + A` abbassa la cadenza se la console rallentasse.

## Prestazioni documentate

Tutti i numeri 0.13.0 seguenti vengono dal vero codice del residente: co-simulazione dello stream (gioco emulato, residente in un emulatore ARM con modello dei cicli, ricevitore del PC) e residente iniettato nel gioco emulato (timing mGBA). Non sono misure fisiche.

| Evidenza | Risultato | Interpretazione |
|---|---|---|
| Sessione fisica 0.10.0 | 20,16 frame ricevuti/s medi, con forti scatti camminando all'aperto | La media nasconde intervalli molto peggiori |
| 0.13.0, co-simulazione fermo / corsa / cammino verticale | 60 frame dello stream ogni 60 del gioco; 250 / 250, 299 / 299 e 298 / 299 frame identici pixel per pixel | Le scene di cammino sono esatte nel modello |
| 0.13.0, co-simulazione menu (Start, Pokedex) | 497 / 497 frame pubblicati identici (0.12: 315 / 533); immagine tenuta nei cambi scena fino a circa 0,9 s | Spariti i tile vecchi nel modello |
| 0.13.0, co-simulazione battaglia selvatica / Centro Pokemon | battaglia 59,1 frame ogni 60, 672 / 690 identici (0.12.0: 104 / 644); Centro 741 / 769 identici | La battaglia viene trasmessa invece di restare ferma |
| 0.13.0 iniettata nel gioco emulato | camminando 598 / 600 iterazioni come senza residente, 600 tick su 600 VBlank; la transizione arriva alla battaglia; salvataggio identico tranne il tempo di gioco | Ritmo e salvataggio conservati in emulazione; audio non misurato |
| 0.13.0, fisica | nel registro hardware (dal 2026-09-30): cammino fluido, 1,6-1,9 s per mostrare un edificio dopo una porta | Riferimento della linea stabile |
| 0.16.0, residente dentro il gioco emulato (`emu_stream_bench.py`; con la 0.13.0 dà 100 frame per la porta del Centro Pokemon, i log della console 98-111) | frame dal cambio di scena all'immagine completa, 0.13.0 -> 0.16.0 prima visita / visite successive: ingresso nel Centro 100 -> 62 / 58, uscita 105 -> 56 / 48, apertura Pokedex 70 -> 50 / 44, chiusura 81 -> 44 / 41, inizio lotta 61 -> 45 / 43; cambi di scena del gioco negli stessi frame che senza residente | I cambi di scena durano circa la metà; in emulazione il gioco non rallenta |
| 0.16.0, fisica (2026-10-12) | 1996 tick ricevuti, 56% con blocchi ancora in coda, nessun errore nei pacchetti; dati fermi durante una lotta | Inviare la grafica non tiene il passo delle lotte |
| 0.17.0, residente dentro il gioco emulato contro il ricevitore del PC (`replica_bench.py`) | nessuna immagine mancante; immagini con almeno un pixel diverso: lotta 1 / 1413, surf 1 / 1395, inizio lotta 38 / 1368, gioco casuale 1-138 / circa 3900; prima sincronizzazione 82-126 frame | Mosse ed effetti riga per riga interi; i due lati sono lo stesso emulatore |
| 0.18.0, suono del PC contro la console emulata | 23 partite, differenza mediana al massimo 1.6 dB per banda; con i tempi di arrivo veri di una sessione di 58 minuti, nessuna interruzione | [Riepilogo](test-results/software-v0.18.0/summary.json). Non ancora ascoltato con la console vera |
| 0.17.0, fisica (2026-12-30) | due sessioni, 4,5 e 58 minuti: 223.172 frame ricevuti, nessuno mancante, 59,73 al secondo, una sincronizzazione per sessione; per l'utente "funziona a meraviglia" | [Riepilogo](test-results/hardware-v0.17.0/summary.json). Velocità piena della console sul cavo vero; sull'hardware le immagini non sono confrontate pixel per pixel |

I risultati fisici della 0.11.0 o precedenti non si applicano. Refresh del browser, frame dello stream e fluidità del GBA sono misure separate; frame interpolati o ripetuti non sono mai contati come nuovi frame dello stream.

[Registro hardware](docs/VALIDAZIONE-HARDWARE.md) · [Risultati software](test-results/software-v0.17.0/summary.json) · [Limiti e sviluppo futuro](docs/ARCHITECTURE.md#italiano)

## Origine e crediti

Il lavoro nasce dagli esperimenti di hacke e Lain con adattatori Link, collegamenti online e un progetto separato per giocare insieme a Smeraldo. L'unione delle repository è prevista in futuro. **Il software cooperativo non è attualmente incluso né presentato come una funzione di GBMirroring.**

Ringraziamenti a [agtbaskara](https://github.com/agtbaskara/game-boy-pico-link-board) per la scheda, [Celio-Link](https://github.com/Celio-Link) per il trasporto e la sequenza PIO da cui deriva il multiboot, agli autori dei moduli `mb_multi.py` e `usb_link.py` forniti al progetto, a [pret/pokeemerald](https://github.com/pret/pokeemerald) per le strutture del gioco, a [mGBA](https://github.com/mgba-emu/mgba) per il renderer e a Pico SDK, TinyUSB, Python, PyUSB e libusb.

[THIRD_PARTY.md](THIRD_PARTY.md) documenta attribuzioni e distribuzione. Nessuna ROM commerciale o salvataggio è incluso. Pokémon e Nintendo identificano la compatibilità; il progetto è indipendente, non affiliato né approvato dai titolari. La pubblicazione documenta il lavoro e la sua cronologia, senza rivendicare esclusività o priorità su altri progetti.

## Orientarsi e contribuire

`firmware/emerald-stream` contiene il residente corrente (`emerald-columns` è la baseline 0.11.0); `firmware/unified` il firmware Pico; `tools` launcher, protocolli e test; `native/renderer` l'adattatore del renderer e i sorgenti mGBA corrispondenti; `runtime` le dipendenze portatili; `dist` i binari versionati; `test-results` le evidenze selezionate; `docs` le guide.

Per una segnalazione indica versione, adattatore/cavo, lingua e revisione della cartuccia, scena e comportamento sul GBA. Controlla i rapporti prima di caricarli: i log grezzi possono contenere percorsi locali o identificativi dei dispositivi. Non allegare ROM o salvataggi. Vedi [CONTRIBUTING.md](CONTRIBUTING.md#italiano).
