# Storico

## 0.18.0 (solo PC) - Audio nella pagina

Programma GBA (0.17.0) e Pico (0.8.1) invariati: nulla da reinstallare. **Audio mai ascoltato con la console vera**: misure in `test-results/software-v0.18.0`.

- La copia del gioco sul PC produce anche il suono; ogni immagine porta con se quello del proprio frame. Sul cavo non passa nulla in piu.
- Pagina: **Attiva audio** e volume, ricordati per le volte successive. Il browser permette il suono solo dopo un clic. In OBS (`/?clean=1`) parte da solo; `&audio=0` lo toglie. In un browser normale la vista pulita resta muta, salvo `&audio=1`, per non sentire doppio.
- L audio segue l immagine: compensa la differenza tra l orologio del GBA e quello della scheda audio (al massimo 0,5%), sfuma quando mancano dati invece di fare un clic, aspetta le cuffie lente (Bluetooth).
- **Con l audio acceso il ritardo della pagina passa da 120 a circa 210 ms.** Rigiocando i tempi di arrivo veri della sessione del 2026-12-30, con 120 ms il suono si sarebbe interrotto 435 volte in 58 minuti; cosi mai. I frame piu tardivi arrivano dopo 133 ms.
- La copia non viene piu ricaricata a ogni frame: faceva ripartire 60 volte al secondo le note a onda quadra. I frame che servono alla copia per finire un lavoro non si sentono. Le immagini sul banco sono le stesse di prima.
- Suono del PC contro quello della console emulata: 23 partite, differenza mediana al massimo 1.6 dB per banda, 99% delle finestre entro 6.6 dB; mai la musica sbagliata.
- Il driver audio non si corregge durante il gioco: se la musica non fosse quella giusta, **Ripristina immagine** la riallinea (breve pausa). I programmi S, P e B restano senza audio.

## 0.17.0 - Il PC esegue la stessa partita: immagine intera a ogni frame, mosse ed effetti compresi

**Provata sulla console il 2026-12-30, dopo la pubblicazione: per l utente "funziona a meraviglia".** Due sessioni, 4,5 e 58 minuti: 223.172 frame ricevuti, nessuno mancante, 59,73 al secondo, una sola sincronizzazione per sessione (`test-results/hardware-v0.17.0`). Le misure qui sotto, fatte prima, sono in emulazione (`tools/replica_bench.py`, riepilogo in `test-results/software-v0.17.0`). Su **S** resta il programma stabile 0.13.0, su **P** lo 0.16.0.

- **Perche le mosse si vedevano rotte.** Dai log della console il collegamento porta circa 75-80 parole per frame in lotta e 165-180 camminando; una mossa ne cambia da 20 a 50 volte tante. Inoltre gli effetti riga per riga (onde, tremolii, sfondi delle mosse) non venivano trasmessi. Nessuna compressione colma quella distanza: inviare la grafica era la strada sbagliata.
- **Nuovo metodo.** Il GBA non invia piu immagini. A ogni VBlank dice cosa e entrato nel gioco: tasti, generatore casuale, orologio, e se il gioco aveva finito il frame. Il PC esegue la copia della *tua* cartuccia (gia presente in `runtime/cache`) con la libreria mGBA gia nel pacchetto, un frame per ogni frame della console, e disegna l immagine completa.
- **La console resta la verita.** Il GBA invia a rotazione l hash delle sue 372 pagine di memoria (EWRAM, IWRAM, VRAM, tavolozze, oggetti); se una pagina del PC e diversa il PC la chiede e la sostituisce. Il driver audio non si ripara a pezzi (liste collegate): solo nelle sincronizzazioni complete.
- **Sincronizzazione.** A SELECT + L + R il gioco si ferma una volta per circa 1,2-2 secondi mentre il PC allinea la memoria. Se il collegamento perde piu di 256 frame, o la copia si blocca, se ne fa un altra piu breve. Senza risposta dal PC il gioco riparte da solo dopo circa mezzo secondo.
- Un buco nei dati fino a 256 frame viene richiesto e recuperato: nessun frame saltato.
- La copia non puo scrivere salvataggi: gli accessi alla memoria flash sono sostituiti nella sola immagine in memoria del PC. Sulla console il salvataggio e quello del gioco; in emulazione e identico con e senza residente (`test_save_integrity.py`).
- **Pico 0.8.1 necessario** (lo stesso UF2 della 0.14.1/0.16.0): senza la sua risposta lunga la 0.17.0 non si sincronizza. Con lo 0.7.0 scegliere S.
- Pagina: stato "Risincronizzo", buffer 120 ms. Launcher: INVIO = 0.17.0, S = 0.13.0, P = 0.16.0, R riprende l ultimo programma caricato, B = 0.11.0.
- Misure in emulazione, immagini diverse anche per un solo pixel / immagini mancanti: lotta 1 / 0 su 1413, surf 1 / 0 su 1395, inizio lotta 38 / 0 su 1368 (strisce della transizione spostate di un frame); gioco casuale 1-138 / 0 su circa 3900. Prima sincronizzazione 82-126 frame.
- Trovato durante le prove: in lotta il gioco estrae due numeri casuali per VBlank, non uno; il valore viene ora letto prima del gestore del gioco. Senza, la copia ogni tanto si perdeva durante le mosse.
- Trovato nei log locali: la 0.16.0 **e** stata eseguita sulla console il 2026-10-12 (`test-results/hardware-v0.16.0`): 1996 tick, 56% con blocchi ancora in coda, dati fermi durante una lotta. La risposta del Pico 0.8.1 arriva al GBA. Le note della 0.16.0 qui sotto, scritte prima, dicono "nessuna prova fisica".
- Limiti: solo Smeraldo italiano BPEI rev. 0; audio non trasmesso; con cavo collegato ad altri giocatori non funziona (la porta Link e occupata dallo streaming); se la console reale e l emulatore divergono in modi che il banco non puo mostrare, si vedranno pagine corrette in ritardo o altre brevi pause.

## 0.16.0 - Programma GBA nuovo: cambi di scena in meta tempo, dissolvenze calcolate, nessun rallentamento del gioco

Nessuna prova fisica: l utente ha chiesto di non provare piu sulla console. Tutto e stato misurato su due banchi software (vedi sotto e `test-results/software-v0.16.0`). La linea stabile (programma GBA 0.13.0) resta nel pacchetto: all avvio **S** carica quella.

- **Nuovo banco, piu fedele.** `tools/emu_stream_bench.py` fa girare il residente vero *dentro* il gioco emulato (mGBA): interrupt del gioco, frame occupati e tempo preso dal residente sono quelli dell emulatore. Con il residente 0.13.0 l ingresso nel Centro Pokemon dura 100 frame, contro 98-111 nei log della console; il vecchio banco (residente accanto al gioco, su un modello dei tempi) ne dava 29, per questo le versioni 0.13.1-0.14.1 sembravano buone e sulla console non lo erano. Il vecchio banco (`cosim_stream.py`) resta per confrontare ogni immagine pubblicata con quella vera.
- **Trovato cosa succede dopo una porta.** Il gioco cerca l adattatore wireless per circa 35 frame: 240 attese da 27 righe su un timer, con la nuova scena gia in memoria. Il residente 0.13.0 lo vedeva come "gioco occupato" e non inviava nulla. Ora invia dentro quelle attese solo quello che finisce prima della scadenza del timer del gioco: nel gioco emulato l ingresso e l uscita avvengono negli stessi frame del gioco da solo (`test_scene_entry.py`). Una prima versione che usava tutto il frame allungava l ingresso di 50 frame: il nuovo banco l ha mostrato subito.
- **Blocchi annunciati.** Durante un caricamento il GBA invia l hash del blocco (6 parole invece di 130); il PC lo ritrova tra i contenuti gia visti (`runtime/cache/blocchi-visti-2.bin`, anche da una sessione all altra) o nella propria copia della cartuccia (grafica compressa e, con la nuova libreria `runtime/native/gbm_blocks.dll`, anche quella copiata tale e quale) e lo dice al GBA attraverso il Pico 0.8.1. L hash annunciato e a 64 bit. Il PC mostra la scena solo quando il GBA, ricevuta la risposta, ha ricontrollato il blocco: mai tile dell annuncio al posto di quelli veri.
- **Dissolvenze calcolate.** In una dissolvenza il gioco cambia meta tavolozza a ogni frame (260 parole, piu di quanto un frame occupato trasporta): l immagine restava ferma fino alla fine. Ora il GBA invia l hash della tavolozza con colore e passo; il PC la ricalcola dalla tavolozza non sfumata e la usa solo se l hash coincide. Se il PC non riesce a seguirla si torna ai blocchi normali.
- **Tavolozza dopo i tile.** Durante un caricamento la tavolozza aspetta i tile invece di occupare il cavo; i tick senza la propria tavolozza non vengono mostrati.
- Uno slot di controllo senza risposta valida viene tollerato due volte di seguito prima di rinunciare agli annunci (sulla console il Pico non risponde quando e indietro con il flusso).
- Mappe di sfondo annunciate come blocchi al cambio di scena; verdetto chiesto subito dopo un keyframe; niente piu keyframe periodico quando il PC risponde (bloccava l immagine mezzo secondo ogni dieci minuti).
- Tolti per fare posto (il residente occupa tutti i 12416 byte disponibili): il tasto SELECT + R + A che dimezzava la cadenza, il contatore dei tick, le parole del tick precedente e il segnale di scena sconosciuta nella telemetria, le patch dei due blocchi OAM alti (cambiano 2-6 volte in 300-900 frame).
- PC: lo stesso visualizzatore segue il residente 0.16.0 e lo 0.13.0 (lo riconosce da un bit del pacchetto); dopo un keyframe viene mostrato solo il frame completo; `pacchetti.jsonl` viene chiuso all uscita. `test_sd_video.py` usava ancora il formato 0.11 e restava bloccato: ora prova il visualizzatore con il flusso attuale e la risposta al GBA.
- Il gioco toglie il proprio callback VBlank per qualche frame mentre cancella e ridisegna la VRAM: lo 0.13.0 aspettava il callback successivo per considerare tutto da verificare, e con le dissolvenze calcolate la pagina mostrava un frame con i tile vecchi all apertura dei menu. Ora tutto e da verificare gia da quel momento.
- Misure sul banco fedele, frame dal cambio di scena all immagine completa (0.13.0 -> 0.16.0 prima visita / visite successive): ingresso nel Centro 100 -> 62 / 58 (per 43 di questi il gioco e occupato o in attesa, a schermo nero); uscita 105 -> 56 / 48; apertura Pokedex 70 -> 50 / 44, chiusura 81 -> 44 / 41; inizio lotta 61 -> 45 / 43; scena di lotta 26 -> 14; avvio dello stream 55 -> 27-42. Passo del gioco invariato in tutte le scene (cambi di scena negli stessi frame, +-1).
- Confronto immagine per immagine (vecchio banco, stesso metodo per le due versioni): vedi `test-results/software-v0.16.0/summary.json`.
- **Pico 0.8.1** (`dist/gbmirroring-unified-v0.8.1.uf2`, lo stesso file della 0.14.1) necessario per annunci e dissolvenze. Con lo 0.7.0 il residente 0.16.0 funziona ma senza verdetto non rende meglio dello 0.13.0 (sul banco delle immagini pubblica meno frame nei cambi di scena): in quel caso scegliere S. Lo 0.8.1 funziona anche con il residente 0.13.0.
- Limiti: mai provato su console; il banco fedele non ha cavo, Pico ne PC veri (la risposta del PC viene scritta in memoria da una build di prova del residente, per il resto identica); gli effetti di lotta che cambiano parte di una tavolozza viaggiano come prima.

## 0.15.4 (linea stabile, solo PC) - Trovato il ritardo: la riproduzione restava indietro dopo ogni attesa

- Risultato hardware 0.15.3 (log-20261011-192312, riepilogo in test-results/hardware-v0.15.3): per l utente nessun cambiamento, stessi problemi; il browser risulta fermo (0 fps mostrati, 96 frame in coda, 3233 scartati) mentre lo stream arriva a 60 fps senza errori.
- Causa, riprodotta fuori dal browser facendo passare i tempi di arrivo del log nella riproduzione (`playout.js`): dopo una pausa di oltre un secondo (cambio di scena) la linea del tempo ripartiva dal primo frame rilasciato; i frame rilasciati insieme coprono fino a un secondo di tempo di gioco, quindi tutto il resto veniva programmato con quel ritardo in piu. A ogni attesa il ritardo cresceva e oltre 1,6 s la coda (96 frame) traboccava prima che un frame diventasse visibile: immagine ferma. Sul log: 8007 frame mostrati su 11337, con blocchi di 4, 3 e 42 secondi. Il difetto esisteva dalla 0.13.0 ma con soli 12 frame conservati valeva al massimo 0,2 s; le versioni che conservano piu frame (dissolvenze, attese complete) lo hanno reso visibile. E la causa del "ritardo di quasi 3 secondi" e di buona parte dei glitch segnalati dalla 0.15.0 in poi.
- Correzione: il frame piu recente non viene mai programmato oltre il ritardo di buffer (200 ms); l eccesso viene tolto a tutta la coda. Stessi tempi di arrivo: log 0.15.3 11073 mostrati su 11337 senza blocchi oltre le attese reali dei cambi di scena (1-2 s); log 0.15.2 7206 su 7391; log 0.15.0 8487 su 8690; log 0.13.0 invariato (21306 su 21322).
- Programma GBA e Pico invariati.

## 0.15.3 (linea stabile, solo PC) - Via il ritardo e i frame intermedi sbagliati

- Risultato hardware 0.15.2 (log-20261011-191536, riepilogo in test-results/hardware-v0.15.2): glitch in lotta, fuori e nei menu; quasi 3 secondi di ritardo tra il GBA e la pagina.
- Entrambi vengono dalla riproduzione introdotta nella 0.15.1, che mostrava tutti i frame arrivati insieme senza scartarne. (1) Ritardo: dopo ogni cambio di scena i frame trattenuti arrivano vecchi di 1-2 s e, senza scarti, il ritardo restava finche l immagine non stava ferma (nel log: 51 frame in coda, 1,3 s di ritardo massimo registrato dal browser; la pubblicazione dal PC ritarda al massimo 0,7 s). (2) Glitch: i frame intermedi di un attesa non sono stati fedeli del gioco (grafica finale con registri e mappe precedenti); prima venivano quasi tutti saltati, la 0.15.1 li mostrava.
- Ripristinata la riproduzione della 0.15.0 (quella del "muovendosi e perfetto") e il limite di 12 frame conservati per attesa.
- Restano dalla 0.15.1/0.15.2: ai cambi di scena, a inizio e fine lotta l immagine esce solo completa; dentro una lotta esce dopo al piu 8 tick.
- Limite noto: le mosse con molta grafica perdono di nuovo una parte dei frame, come nella 0.15.0; mostrarle intere senza ritardo richiede che il GBA trasmetta di piu, cioe una modifica al suo programma. Programma GBA e Pico invariati.

## 0.15.2 (linea stabile, solo PC) - Le mosse si vedono mentre la loro grafica arriva

- Risultato hardware 0.15.1: quasi tutte le mosse che mettono molta grafica a schermo (Surf e simili) non si vedono. Causa: la 0.15.1 aspettava l immagine completa in ogni situazione; durante una mossa la grafica cambia per tutta la sua durata, l immagine non e mai completa e la pagina restava ferma fino alla fine, conservando solo gli ultimi 30 frame.
- In lotta (callback VBlank della lotta) e senza un cambio di scena in corso (meno di 250 blocchi mancanti) l immagine viene ora mostrata dopo al piu 8 tick anche se mancano blocchi: la mossa si vede mentre i suoi disegni si completano. Cambi di scena, inizio e fine lotta restano in attesa dell immagine completa.
- Sugli stessi pacchetti del log 0.15.0: 10 rilasci incompleti, tutti dentro le lotte con 2-11 blocchi mancanti; nessuno ai cambi di scena.
- Limite noto: lo sfondo di una mossa come Surf (un centinaio di blocchi) arriva in circa mezzo secondo, quindi i primi istanti della mossa mostrano lo sfondo che si riempie; gli effetti riga per riga non sono trasmessi dal programma GBA 0.13.0. Programma GBA e Pico invariati.

## 0.15.1 (linea stabile, solo PC) - Niente immagini incomplete, niente frame scartati nelle lotte

- Risultato hardware 0.15.0 (programma GBA 0.13.0, Pico 0.7.0; log-20261007-163038, riepilogo in test-results/hardware-v0.15.0): "muovendosi e perfetto"; restano problemi entrando nelle strutture e nelle lotte: molte mosse non vengono mostrate, bug grafici dopo la lotta, grafica di inizio lotta caricata male.
- Immagini incomplete: 7 volte in 156 s la pagina ha pubblicato l immagine con 15-40 blocchi ancora mancanti (inizio lotta, ritorno dalla lotta, ingresso in struttura). La regola rilasciava dopo 30 tick appena i blocchi mancanti scendevano sotto 40. Ora si aspetta finche arrivano tutti (limite 240 tick). Stessi pacchetti del log con la nuova regola: nessun rilascio incompleto, attese piu lunghe di pochi tick (per esempio 65 -> 74).
- Mosse non mostrate: in lotta i frame arrivano spesso a gruppi (attese di 2-12 tick nel 36% dei tick) e la riproduzione nel browser, per recuperare, ne scartava fino a due su tre; inoltre oltre 12 frame in attesa i piu vecchi venivano eliminati. Ora i frame arrivati insieme vengono mostrati tutti, in ordine; il ritardo si recupera saltando i frame identici al precedente (testo fermo, schermata ferma) e solo oltre 12 frame distinti di ritardo se ne scarta uno per aggiornamento. Frame conservati per attesa: 30.
- Programma GBA e Pico invariati (0.13.0 e 0.7.0).

## 0.15.0 (linea stabile) - Programma GBA 0.13.0 e Pico 0.7.0 invariati, miglioramenti solo sul PC

- Dopo la 0.13.0, l unica giudicata buona sull hardware ("funziona divinamente", 2026-09-30), le versioni 0.13.1, 0.13.2, 0.14.0 e 0.14.1 (con Pico 0.8.0/0.8.1) sono risultate peggiori o uguali per l utente pur superando la co-simulazione, che concede al GBA piu tempo libero e piu banda di quanti ne abbia la console. Quelle versioni restano nel ramo `main` e non sono consigliate.
- Questa linea riparte dalla 0.13.0: il binario caricato sul GBA e `gbmirroring-emerald-v0.13.0.gba`, identico a quello provato, e il Pico resta lo 0.7.0. Nessun firmware nuovo.
- Sul PC restano i miglioramenti che non dipendono dal GBA: ogni frame trattenuto conserva la propria copia della VRAM (pose di corsa sbagliate), la dissolvenza della nuova scena viene riprodotta dopo un caricamento, la riproduzione nel browser recupera il ritardo senza scartare la coda, e il log scaricato contiene `pacchetti.jsonl` con ogni pacchetto ricevuto.
- Co-simulazione con il residente 0.13.0 (non hardware): corsa 299/299 frame identici, lotta 672/690, menu 564/567, ingresso nel Centro Pokemon 764/833.
- I sorgenti in `firmware/emerald-stream` di questo ramo sono quelli della 0.13.2 e non corrispondono al binario caricato; il sorgente del binario 0.13.0 e al commit 40ffdd4.
- Non ancora provata su console in questa combinazione.

## 0.13.2 - Riproduzione senza accumulo di ritardo, blocchi noti per primi, dissolvenze complete

- Risultato hardware 0.13.1 (log-20261002-174228, riepilogo in test-results/hardware-v0.13.1): in esplorazione scatta di piu e nelle lotte e nelle case ci sono piu glitch. Il log del PC mostra 14 azzeramenti della coda del browser in 87 s (0.13.0: 9 in 378 s), 48,6 fps nel browser e, nel campo, 24 rilasci forzati: durante la camminata continua i 24 blocchi mappa di ogni passo di scorrimento restavano in attesa per 7 tick su 8, la pagina tratteneva l immagine fino a 31 frame e poi la mostrava tutta insieme.
- Browser (`playout.js`): il recupero del ritardo della 0.13.1 accumulava uno sfasamento permanente (608 ms su quel log) e provocava azzeramenti. Ora i frame arrivati in ritardo in blocco (dissolvenze dopo un caricamento) vengono mostrati in ordine, qualche frame in piu per aggiornamento finche il ritardo e rientrato, senza scartare la coda; l azzeramento scatta solo oltre 3 s di ritardo. Simulato sul log: 4673 frame mostrati su 4765 e 3 azzeramenti (la riproduzione della 0.13.0 mostrava 1041 frame su 4765 su quel log).
- Residente: i blocchi noti come modificati (copie in coda del gioco, scorrimento della mappa) vengono inviati per primi; i blocchi solo in verifica (audit a rotazione, tile degli sprite visibili) usano il tempo rimasto. Prima la verifica di molti blocchi sprite ritardava i 24 blocchi mappa di un passo di scorrimento. Il tick non usa piu meta del tempo libero del frame precedente (era 33,5 contro 29,4 righe di media nel campo in co-simulazione).
- La modalita "tick pesante" (poche righe) scatta solo se il gioco e occupato al VBlank, il suo gestore finisce tardi o il tempo libero misurato e basso; la mancanza di un controllo di tempo libero non basta piu. Nuova telemetria nel log: tempo libero misurato (`idle_slack`) e tick pesanti (`heavy_tick`).
- Dissolvenze: durante un caricamento le copie di tile dalla ROM arrivate dopo entrano in tutti i frame trattenuti (prima la dissolvenza mostrava la scena vecchia con la palette nuova); durante la camminata ogni frame trattenuto conserva la propria posa degli sprite.
- Il residente occupa 7756 byte, EWRAM quasi piena (20 byte liberi); carico utile massimo 216 parole, 5 richieste ROM per VBlank.
- Non ancora provata su console; firmware Pico invariato (0.7.0).

## 0.13.1 - Battaglie senza scatti, effetti per riga, animazioni e dissolvenze

- Risultato hardware 0.13.0 (log-20260930-184140, riepilogo in test-results/hardware-v0.13.0): "funziona divinamente", restano glitch qua e la: animazioni di corsa a volte sbagliate, mosse come Surf non corrette, cambi mappa e ingresso in battaglia con schermo nero invece della transizione, barra HP che scende a scatti.
- Battaglia a scatti: il 70% dei salti di frame era in battaglia, dove il gioco a volte e ancora occupato al VBlank o il suo gestore finisce dopo la riga 224; il residente saltava il tick. Ora in quei frame manda comunque registri, palette e OAM entro poche righe; salta tre tick su quattro solo in un lungo periodo occupato (salvataggio, caricamenti). Gioco emulato in battaglia: 900 tick su 900 (prima 845).
- Barra HP e sprite ridisegnati sul posto: nel tempo libero, ogni frame, vengono verificati i tile di tutti gli sprite visibili (dalla OAM), non solo a rotazione.
- Animazioni di corsa: un frame trattenuto dal PC usava la VRAM piu recente, quindi la posa successiva dello sprite (copiata dalla ROM nel tick dopo) compariva nella posizione precedente. Ogni frame trattenuto ora ha la propria copia della VRAM, completata solo dai blocchi inviati come contenuto (19% dei frame del campo era trattenuto nella prova hardware).
- Effetti per riga: il residente legge `gScanlineEffect` (0x02039b28 in BPEI) e invia la tabella per riga (record tipo 13) quando cambia; il renderer nativo applica il registro riga per riga (`gbm_render_lines`). Intro della battaglia nel gioco emulato: 0 pixel sbagliati su 183 frame (senza: 586.996). Le transizioni che programmano il DMA da sole non sono ancora riprodotte (un tentativo euristico peggiorava l immagine ed e stato tolto).
- Renderer ricompilato con Zig 0.16.0 (clang, statico; scaricato con permesso, sha256 verificato): pixel identici alla DLL MSVC precedente su 120 frame.
- Cambi scena: il PC riproduce gli ultimi frame trattenuti (fino a 40, i neri del caricamento ridotti a uno) cosi la dissolvenza della nuova scena si vede; il browser recupera poi il ritardo riproducendo un po piu veloce. La verifica completa della VRAM non riparte piu quando il gioco resta senza callback VBlank durante il caricamento; il tick usa fino a meta del tempo libero del frame precedente (max 60 righe) e il lavoro nel tempo libero arriva alla riga 156.
- RAM: lo stage di avvio del loader ora gira dentro la tabella delle firme del residente (azzerata al primo keyframe), liberando 256 byte; code di copia ROM 6 richieste, 4 conferme per tick; contatori di debug solo nelle build di sviluppo.
- La statistica "salti di sequenza" della pagina conta solo le perdite reali (i pacchetti del tempo libero non generano immagini).
- Salvataggio: `test_save_integrity.py` passa (flash identica al gioco senza residente, salvo il tempo di gioco; checksum valido). Non provata su console; firmware Pico invariato (0.7.0).

## 0.13.0 - Tempo libero del gioco, interrupt mai bloccati, firma dei blocchi corretta

- Richiesta dopo la prova hardware 0.12.3: la battaglia non crasha piu ma resta un fermo immagine; entrando nelle case, nelle informazioni dei Pokemon e nei menu molti glitch grafici. Obiettivo: uno streaming come il gioco vero, senza toccare il salvataggio.
- Firma dei blocchi (causa dei glitch persistenti nei menu, presente anche in 0.12): la parte xor-rotazione di `hash_begin` ignorava le parole a tinta unita (0x11111111 ruotata si annulla) e, ripetendosi ogni 32 parole, non distingueva le due meta di un blocco scambiate; il GBA credeva che il PC avesse gia quel contenuto e non lo reinviava, e il tile sbagliato restava a schermo per decine di frame (riprodotto nella co-simulazione alla chiusura del Pokedex e con una riga vuota in un blocco a tinta unita). Ora la prima firma e una catena moltiplicativa (FNV-1a su parole) e dopo ogni gruppo di otto parole entrambe vengono rimescolate; il PC usa la stessa funzione (`stream_hash`), verificata contro il codice ARM (`test_block_hash.py`).
- Tempo libero: Smeraldo non ferma la CPU in attesa del VBlank, gira nel ciclo `WaitForVBlank` (0x080008c6). Il timer 1 (fermo durante il gioco, voce vuota nella tabella interrupt) controlla ogni dieci righe se il gioco e in quel ciclo con il flag VBlank spento; allora il residente legge le code di copia e invia i blocchi in attesa (nuovo pacchetto tipo 13) e verifica il resto della VRAM, fino alla riga 150, iniziando un blocco solo se c e il tempo di finirlo (costo misurato in mGBA: circa sei parole per riga).
- Interrupt mai bloccati: tick e lavoro nel tempo libero girano in modalita di sistema con gli interrupt abilitati. Prima del gestore del gioco il residente esegue un solo confronto. Via la modalita corta della 0.12.2/0.12.3 che nelle scene sconosciute (battaglia) riduceva i tick quasi a zero: era la causa del fermo immagine.
- Controllo "gioco occupato" corretto: usa l indirizzo interrotto salvato dal BIOS (prima leggeva l indirizzo di ritorno nel BIOS e non scattava mai). Con il gioco occupato (salvataggio, caricamenti) il residente salta fino a sette tick e non controlla il tempo libero; nei frame pesanti il tick e limitato dal tempo che il gioco ha lasciato libero nel frame precedente.
- Dopo un cambio scena tutti i blocchi non verificati contano come in attesa: il PC tiene l ultima immagine completa (la pagina mostra "Caricamento scena...") invece di mescolare tile vecchi e nuovi; dopo un attesa lunga mostra solo l ultimo frame completo. Le copie osservate prima del VBlank vengono applicate solo dopo il VBlank. CRC-32 in ARM nella IWRAM.
- Verifiche nuove: `test_battle_transition.py` (residente vero iniettato nel gioco emulato: la transizione di battaglia arriva alla battaglia; camminando il ciclo principale del gioco resta uguale al gioco senza residente, un tick per VBlank), `test_save_integrity.py` (salvataggio con e senza residente: flash identica tranne il tempo di gioco, pochi frame in meno perche il gioco occupato gira un po piu lento, e il suo checksum, valido), `measure_injected.py`, co-simulazione con il tempo libero (`--idle-start`).
- Risultati solo software (test-results/software-v0.13.0): co-simulazione fermo/corsa/verticale 60 frame su 60, 250/250, 299/299 e 298/299 immagini identiche; menu 497/497 identiche (0.12: 315/533); Centro Pokemon 741/769; battaglia 59,1 frame su 60, 672/690 identiche (0.12.0: 104/644). Gioco emulato con il residente: camminando 598/600 iterazioni come senza residente e 600 tick su 600 VBlank; in battaglia 900 tick su 900 e ritmo identico. Non provata su console; il firmware Pico 0.7.0 non cambia. Residente 6968 byte, loader 10656 byte.
- English: 0.13.0 fixes a block-hash weakness (swapped block halves hashed equal, leaving stale tiles in menus), streams queued graphics in the time Emerald spends spinning in WaitForVBlank (timer 1, packet type 13), never holds off the game's interrupts, and keeps the last complete image during scene changes. Save written with the resident is identical except for the play-time clock. Software-verified only.

## 0.12.3 - Il crash della battaglia: lettura delle code dentro il callback VBlank

- Causa del crash all inizio delle battaglie selvatiche, presente da 0.12.0 e riprodotta ora nell emulatore iniettando il residente vero nel gioco (`tools/test_battle_transition.py`): la transizione di battaglia genera un interrupt per riga; il residente eseguiva `observe()` prima del gestore IRQ del gioco e un ritardo di poche centinaia di cicli in quel punto (misurato: 1-5 cicli di attesa passano, 10 no) faceva perdere la sincronia degli interrupt di riga; il contatore VBlank del gioco si fermava (112 interrupt per frame invece di 228) e la console si bloccava. Ritardi dopo il gestore (fino a 25 righe) non danno problemi.
- Correzione: il wrapper IRQ non fa piu nulla prima del gestore (gli interrupt diversi dal VBlank saltano direttamente al gioco). Le code di copia (DMA3, animazioni tileset, sprite) sono lette da un piccolo thunk installato in `gMain.vblankCallback` solo nei tre callback noti (campo, Pokedex, squadra) e leggono al massimo 20 richieste per VBlank; se ce ne sono di piu si passa alla verifica della VRAM (`mark_all`). In ogni altra scena il callback del gioco non viene toccato.
- Corretto anche un ciclo infinito latente: una richiesta di copia con dimensione zero finiva in `words_equal`, che con 0 byte non termina.
- 0.12.2 (mai da usare): la regola "tick corto se IE contiene VCount" era sbagliata, IE vale 5 (VBlank e VCount) anche nel campo, e portava tutto lo stream a 0 fps. Ora la modalita corta (tick che finisce prima della riga 220, niente patch di layer, niente slot di risposta) vale solo fuori dai callback noti o con HBlank abilitato. Nelle battaglie misurate IE vale 5, poi 69 (VBlank, VCount, timer 3), mai HBlank.
- Il residente occupa 5968 byte; lo stack utile e circa 980 byte.
- Verifica: nel banco di prova con l emulatore due transizioni di battaglia diverse (0x81482c9 e 0x81472b5) arrivano al callback della battaglia con 899 VBlank su 900 frame; la 0.12.0 si ferma al frame 58. Fermo/cammino/corsa emulati invariati. Non ancora provata su console.

## 0.12.2 - Tick solo dentro il VBlank quando il gioco usa gli interrupt di riga

- Risultato hardware 0.12.1 (log-20260930-114237): tick limitati (massimo 99 righe, nessuno oltre 100) ma le battaglie facevano ancora crashare il gioco e restavano glitch in movimento. Causa probabile: nelle battaglie il gioco ascolta gli interrupt HBlank/VCount; il tick del residente girava in modalita IRQ fino a 50-60 righe nel frame successivo, quindi gli interrupt di riga restavano bloccati sulle prime righe visibili e l effetto per scanline si rompeva.
- Ora, fuori dai tre callback noti (campo, Pokedex, squadra) o quando IE contiene HBlank o VCount, il tick deve finire prima della riga 220: budget dalla riga di ingresso (`220 - entry_line`, il tick viene saltato se il gestore del gioco esce dopo la riga 208), niente patch di layer, niente firme da imparare, confronti ROM limitati a 256 parole, niente slot di risposta. Registri, palette e OAM continuano a viaggiare.
- Telemetria per il prossimo log: IE (7 bit) nei bit alti del campo blocchi in attesa, e un identificativo a 8 bit del callback VBlank nei bit alti del numero di record; il riepilogo dei log mostra i valori visti. Il residente riserva 0x100 byte in meno di stack (stack utile circa 980 byte, dimensione massima dei buffer invariata; RQ 8 richieste ROM per tick).
- Non ancora provata su console. I caricamenti di scena restano lenti e i tile arrivano con ritardo mentre si cammina (backlog di 10-18 blocchi con circa 45 righe per tick): limite di larghezza di banda del cavo software, non risolto.

## 0.12.1 - Tick limitati nelle scene sconosciute e pulsante dei log

- Correzione dal risultato hardware 0.12.0 (glitch neri e musica distorta all inizio di una battaglia in erba alta): 915 tick su 19371 duravano oltre 150 righe, fino a 217, con quasi nessun dato da inviare. Lo stadio dei registri scansionava tutta la VRAM senza limite e, dopo otto tick affamati, anche i blocchi perdevano il limite di tempo; il VBlank successivo del gioco partiva in ritardo. Ora la scansione dei blocchi caldi si ferma al blocco 9 e il raddoppio del tempo vale al massimo 2 volte il budget.
- Scene con callback sconosciuta (battaglia): audit a fette di 32 blocchi per tick invece di scansioni continue. Il polling della porta link da parte del gioco (Centro Pokemon) non forza piu la rilettura di tutta la VRAM. Confronti ROM limitati a 1024 parole per tick. Dopo un tick oltre 110 righe il residente salta 6 tick. Flag di telemetria: tick saltati prima del pacchetto e scena sconosciuta.
- Pagina web: pulsante "Scarica log" che crea un solo zip (riepilogo.json, rapporto, frames.jsonl, console, ultimi byte USB, ultimo frame). Lo stesso file viene salvato in dist/emerald-reports a ogni pressione e alla chiusura della sessione. Nuovo `tools/log_summary.py`.
- Verifica software: tick massimo emulato da 153 a 82 righe nel Centro Pokemon; test con callback sconosciuta e con registro link modificato a ogni frame falliscono sulla 0.12.0 (198 righe) e passano sulla 0.12.1. Fermo/cammino/corsa emulati invariati (60/60, 100/99/90%). Riepilogo hardware 0.12.0 in test-results/hardware-v0.12.0. Non ancora provata su console. I caricamenti di scena restano lenti (circa un blocco per VBlank): limite noto.
- English: 0.12.1 fixes ticks that ran whole frames on hardware (unbounded VRAM sweeps after a scene change or link-port polling), which delayed the game's own VBlank; adds a "Scarica log" button that produces one zip with all session logs. Software-verified only; scene loads remain slow.

## 0.12.0 - Un pacchetto per VBlank, copie dalla ROM e patch di layer

- Nuovo flusso 0x700: il residente invia un pacchetto per ogni VBlank con registri, palette e OAM aggiornati e con quanti blocchi VRAM entrano in un piccolo budget di righe; i blocchi rimasti restano in coda e il pacchetto dichiara quanti sono. Il PC (`stream_parser.py`) applica i record a una cache in esecuzione, tiene i frame in ordine finche restano blocchi in coda e li rilascia con il proprio stato; dopo un caricamento lungo mantiene l'ultima immagine completa. Protocollo in docs/PROTOCOLLO-STREAM.md. Pico 0.7.0 invariato: lo slot di risposta resta un END 0x600 ogni 30 VBlank.
- Tempo CPU come vincolo principale (misurato: il gestore del gioco esce attorno alla riga 205). Budget di righe dall'ingresso, con il costo di invio del pacchetto conteggiato; registri, palette e OAM mai trattenuti. Il residente non lavora se, al VBlank, il codice interrotto non e nel BIOS (il gioco e ancora occupato; al massimo tre volte di seguito) e lascia SELECT + R + A per cambiare la cadenza (ogni VBlank, uno su due, uno su tre). Coda delle animazioni dei tileset (0x02037624, contatore 0x03000F34) osservata insieme a coda DMA3 e richieste sprite.
- Copie dalla ROM: il GBA confronta VRAM e ROM parola per parola dopo il VBlank del gioco e invia un riferimento di cinque parole (tipo 10) al posto dei pixel; il PC lo ripete da un'immagine locale della cartuccia (`rom_cache.py`, `runtime/cache/`, esclusa dalla repository). Modo copia della cartuccia dal loader (tasto A al posto di START): 65536 pezzi da 256 byte con CRC32, validati dal PC prima del salvataggio.
- Patch di layer (tipo 12) al posto delle patch per blocco: una sola coppia di colonne o di righe per layer e passo di scorrimento (misurato: 64 parole per layer invece di circa 550 per lo schermo), a pezzi se non entra, con riferimento d'insieme sull'ultimo pezzo. Compressione LZ tolta dal residente: piu lenta dell'invio grezzo.
- Correzioni trovate con il co-simulatore: firma a 32 bit degenere sui blocchi OAM tutti uguali (hash a zero); firme di layer a 16 bit con somma e rotazione che collidevano su voci di mappa consecutive (ora moltiplicazione); le firme dell'altra dimensione vengono ignorate finche un invio a pezzi non finisce.
- Strumenti: `cosim_stream.py` (gioco in mGBA, vero codice ARM in Unicorn con modello dei cicli, ricevitore del PC, confronto dei pixel), `measure_stream.py`, `measure_gameplay.py --run`, build con toolchain locale (`GBM_ARM_TOOLCHAIN`). Test: `test_stream_parser.py` (17), `test_rom_dump.py` (2), `test_stream_resident.py` (controlli 4 + scene).
- Risultati solo software (test-results/software-v0.12.0): con il gioco emulato fermo, camminando, in verticale e correndo lo stream pubblica 60 frame ogni 60 del gioco, 96-100% dei frame identici al frame emulato; ciclo principale del gioco emulato 1197/1198 camminando e 1197/1198 correndo. Menu e cambi scena restano lenti (secondi). Nessuna prova fisica: tempi del Link, audio e browser da verificare su console. 0.11.0 resta disponibile con B.
- English: stream 0.12.0 sends one packet per game frame, replays ROM-sourced copies from a local cartridge image made by a one-time GBA dump mode, patches scrolling maps as one column or row pair per layer, and yields to a busy game. Software-only verification; no physical test yet.

## 0.11.1 - Publication sources and notices / Sorgenti e avvisi per la pubblicazione

- English-first README, Italian counterpart, setup guide, architecture and contribution guidance. Credits: hacke & Lain for concept/direction; GBMirroring development entirely with GPT 6 Astra, preserving upstream authorship.
- GPL-3.0 project license and dependency notices. Supplied legacy Celio UF2 matched byte-for-byte; pinned upstream archive and full supplier patch included with offline reconstruction. All 11 file patches verified. Individual authorship of three pre-existing changes remains unidentified; supplier GPL declaration retained. No claim of a verified identical binary rebuild.
- Current 27-word Celio PIO reference verified; old test now uses the included reference instead of a private development path. No vendor transport code or streaming binary changed. Runtime/firmware integrity checks pass; no hardware test or new FPS claim.
- README inglese/italiano, guida, architettura e contributi. Crediti hacke & Lain e sviluppo GBMirroring interamente con GPT 6 Astra, senza attribuirsi codice upstream.
- Licenza GPL-3.0 e avvisi delle dipendenze. UF2 storico identico a quello ricevuto; base e patch completa incluse, ricostruzione offline verificata su 11 file. Autori individuali di tre modifiche preesistenti non identificati; conservata dichiarazione GPL ricevuta. Nessuna ricompilazione identica certificata.
- Riferimento PIO verificato e percorso privato rimosso dal test. Moduli vendor e binari streaming invariati. Controlli d'integrità superati; nessuna nuova prova hardware o prestazione dichiarata.

## 0.11.0 - Patch delle mappe e scenario Ceneride

- Codec batch 9 per gruppi di quattro colonne nelle mappe. Firme compatte calcolate in ARM e controllo delle due firme integrali sul PC; ripiego sui codec completi se nessun gruppo risulta cambiato. Corrette collisioni strutturate trovate con scene reali.
- Dizionario 64 voci, shadow registri compatto, nessun nuovo lavoro LZ su patch gia selezionate. Mantiene 155 parole per intervento, range RAM e firmware Pico unificato 0.7.0. Loader 5824 byte, residente 4160 byte.
- Fixture Ceneride da copia in memoria del salvataggio locale. Confronto emulato orizzontale 13,64 -> 21,35 FPS; verticale 21,25 -> 21,95; Centro 18,96 -> 20,76. Porto Selcepoli 33,20 -> 31,46: beneficio non uniforme. Main 1198/1200 con e senza cattura.
- Replay di 120 scene congelate: codice ARM reale, GPIO simulato, cache PC identica byte per byte. Verificati codec, fallback RAW, limiti, recupero, boot e firma cartuccia, multiboot simulato e pacchetto portatile. Nessuna certificazione hardware o 30 FPS ovunque; squadra e transizioni restano sotto il target.
- Contatori automatici per regione grafica e codec nei rapporti, senza un secondo test manuale. Utente disponibile ad aggiornare il Pico tra release, mantenendo un firmware unico durante la procedura.

## Collaudo hardware 0.10.0 - target esterno ancora aperto

- Sessione 181547: 4052 frame, 20,16 FPS medi, nessun errore Link o scarto renderer. Stutter esterno in movimento ancora forte secondo l utente; Centro Pokemon fluido anche camminando.
- Aggiornamenti grandi: 17+ blocchi richiedono in mediana 2936 byte e 16 interventi. Rendering PC picco 1,38 ms. Il log non identifica gli indirizzi dei blocchi: la riscrittura dei tilemap durante lo scorrimento rimane un ipotesi da verificare.
- Registrata evidenza ripulita; nessun nuovo binario. Le misure emulatore precedenti non certificano questa scena hardware.

## 0.10.0 - Compressione in RAM veloce e cache ampliata

- Compressione RLE/LZ e patch registri/OAM in IWRAM; sender raggruppato a quattro bit per liberare spazio senza cambiare ordine o polarita. Tolta una copia RAW ridondante. Dizionario 32 -> 128 voci con confronto dei due hash, parser esteso e test del limite 127.
- Scansione selettiva anche per i callback italiani del Pokedex e della squadra, verificati sul codice locale; controllo completo al cambio di callback e fallback conservativo per callback sconosciuti.
- Cammino ripetibile emulato: 667 catture/1200 frame, 33,20 FPS contro 197/1200, 9,81 FPS della 0.9.0. Finestra minima di un secondo: 13 catture; nessuna garanzia di 30 costanti. Ciclo Main: 1197/1200 contro 1198/1200 senza residente. Non sono misure hardware/audio.
- Loader pronto da 5424 byte, residente 3768 byte, Pico 0.7.0 invariato. Avvio unico 14-AVVIA-SMERALDO.bat; B conserva la baseline 0.8.0. Protocollo ARM, compressione, fallback RAW incomprimibile, CRC, boot mGBA e multiboot simulato verificati.
- Persistono tempi di caricamento e cali in alcune scene: squadra stabile circa 23 FPS emulati. Cache iniziale da ROM e trasporto a risorse indipendenti non integrati. Obiettivo 30 sostenuti in ogni situazione ancora aperto.
- Ripristinati ROM e salvataggio locali per i test: entrambi letti senza modificarli, esclusi dalla repository e dal pacchetto.

## Risultato hardware 0.9.0 e prototipo di patch VRAM

- 2327 frame consecutivi, 10,6295 FPS medi, zero CRC/header/gap/render drop. Renderer picco 1,65 ms, coda USB picco 0,49 ms. Utente: circa 30 da fermo, circa 4 camminando; gioco e audio GBA ancora fluidi.
- Transazioni senza modifiche: mediana 78 byte e 1 intervento; con 5-16 blocchi modificati: 1518 byte e 10 interventi; oltre 16 blocchi: 3608 byte e 21 interventi. Il browser non e il collo di bottiglia osservato.
- Prototipo isolato di patch VRAM da 16 byte, con CRC32 del blocco ricostruito per respingere collisioni del filtro CRC16 o riferimenti sbagliati. Cache limitata, ombra registri compattata e dizionario ridotto per rientrare in RAM. Test ARM: modifica di 16 byte ricostruita esattamente in una transazione da 128 byte.
- Replay parziale della coda: confronto ideale 36686 -> 25952 byte su 272 aggiornamenti VRAM noti (-29,3%). Non e un dato sull intera sessione; non basta a dimostrare il passaggio da 4 a 30 FPS.
- Nessuna nuova release. Il prototipo compila solo in build/emerald-sparse; il launcher resta 0.9.0. ROM e salvataggio locali risultano eliminati: per prove reali in emulazione recuperare almeno il file GBA, il salvataggio e opzionale. Il trasporto a risorse separate rimane da completare.

## 0.9.0 - Pacchetti raggruppati e presentazione temporizzata

- Raggruppa piu aggiornamenti grafici sotto un solo header/CRC; controlla limiti e conteggio byte, mantiene compatibilita con la baseline. Scan delle maschere a parole e audit 8/24 blocchi, invece di 24/48. Avvio possibile a ogni VBlank; limite 155 parole per intervento mantenuto, costo totale da verificare sulla console.
- Corretto il controllo quando VCOUNT torna a zero; la scansione cede nelle linee visibili. Maschera finale vuota termina a 393, senza oltrepassare il limite. Test ARM dedicato.
- Residente Thumb/ARM 3936 byte, loader 5600 byte. Restano 816 byte prima dello stack. Pico 0.7.0 invariato. INVIO carica 0.9.0, B conserva 0.8.0.
- Integra renderer nativo, WebSocket, buffer 200 ms e contatore dei frame mostrati nel browser. Fonti native e licenza incluse.
- Ultimo confronto mGBA: 433/410 catture per 600 frame, 600 VBlank in entrambe le finestre. Non sono 43/41 FPS fisici, non certificano movimento, gameplay o audio. Il target riguarda il browser; preservare la fluidita GBA e requisito separato.
- Test ARM/protocollo, batch malformati, CRC, PIO, multiboot simulato, avvio mGBA, viewer e runtime portatile. Nessun test fisico avviato dall agente.
- Restano limiti: transazione globale e snapshot distribuiti, scansione completa fuori overworld, effetti scanline incompleti. Cache iniziale da ROM e trasporto a dipendenze separate non integrati. Non si dichiara completato tutto il piano o garantito il minimo 30 FPS hardware.

## Sviluppo dopo 0.8.0 - percorso PC e dipendenze

- Renderer C diretto, sorgenti mGBA fissati e inclusi con licenza; zero differenze su 900 immagini della sequenza di gioco emulata. Mediana 1,365 ms, p95 2,452 ms sulla macchina di sviluppo.
- WebSocket binario, buffer temporizzato 200 ms e telemetria browser. Test dei modi video, sprite/finestre/blending, socket, presentazione e pipeline senza dispositivi fisici.
- Gestore separato di risorse immutabili con attesa delle dipendenze e controlli su contenuti, epoca, ordine e memoria. Non ancora integrato nel residente/Link.
- Prova isolata del residente Thumb/ARM: recuperati 880 byte, conteggi emulati equivalenti alla baseline. Build soltanto locale e test dedicati; firmware pubblicati invariati.
- Nessun nuovo firmware o tag: 30 FPS hardware, cache automatica e nuovo trasporto restano da completare. Stato in docs/SVILUPPO-30-FPS.md. Release 0.8.0 immutata.

## Analisi hardware 0.8.0 e piano 30-60 FPS

- 3119 frame consecutivi, 10,2575 FPS medi, zero CRC/header/recuperi/salti. Intervalli mediana 60,1 ms, p95 228,2 ms; utente segnala scatti soltanto sul PC. Evidenza selezionata in test-results/2026-09-12-emerald-v0.8.0.
- Utente accetta ritardo 150-250 ms e cache locale automatica dalla cartuccia. Piano strutturale in PIANO-STREAMING-30-60.md: stato rapido, risorse versionate, renderer diretto e presentazione temporizzata. Target minimo circa 30, obiettivo 50+; fattibilita per tutte le scene ancora da verificare.
- Nessun sorgente applicativo, firmware, binario o numero di versione modificato.

## 0.8.0 - Cadenza piu rapida e visualizzatore web

- Hardware 0.7.1: 1059 frame consecutivi, 5,805 FPS medi tra arrivi verificati, gap massimo 2,836 s, tre keyframe. Una richiesta di recupero; 31 payload e 18 header recuperati. Utente conferma scomparsa dei blocchi alternati e migliori transizioni. Evidenza selezionata in test-results/2026-09-12-emerald-v0.7.1.
- Obiettivo aggiornato: la pagina web e l uscita definitiva; UVC autonoma non piu richiesta.
- Avvio cattura ogni 3 VBlank invece di 6; audit 24 blocchi quando rapido, 48 se trascorrono almeno 6 VBlank. Limite di trasmissione per intervento resta 155 parole, soglie VCOUNT e slot feedback invariati. Il maggior numero di catture e la compressione aumentano comunque il lavoro totale, da verificare sul GBA.
- Codec locale LZ di parole, senza cache aggiuntiva persistente: usa riferimenti a sequenze gia presenti nello stesso blocco, solo se piu corto del precedente formato. Costi limitati a 128 parole, decoder con limiti su riferimenti e lunghezze. Sul campione di 200 blocchi raw/RLE della coda hardware: payload 48888 -> 37202 byte (-23,9%); non e una misura dell intero stream.
- Pagina rinnovata, schermo intero, vista OBS pulita, diagnostica richiudibile e metriche distinte. Richieste video senza ritrasmissione dei frame invariati; statistiche aggiornate separatamente una volta al secondo.
- Nuovo loader 0.8.0 pronto; Pico 0.7.0 invariato. B avvia la baseline 0.7.1. Controlli ARM, codec, CRC, viewer HTTP, multiboot simulato e mGBA; in emulazione circa 18 catture/s, non una promessa di FPS hardware. Nessuna modifica al cavo o alla console.

## 0.7.1 - Riduzione dei ripristini e recupero degli errori singoli

- Test hardware 0.7.0: 1038 transazioni, 4,605 FPS tra arrivi verificati, gap massimo 8,609 s, 16 keyframe e 21 richieste di recupero. Utente segnala pause ripetute; evidenza selezionata in test-results/2026-09-12-emerald-v0.7.0.
- Decoder: ricerca limitata di un bit invertito, inserito o perso; accetta soltanto una soluzione unica verificata dal CRC. Header riparati verificati anche contro CRC payload. Errori multipli restano scartati. Le code reali consentono il recupero di tre header e un payload; replay parziale, non certifica tutta la sessione.
- Ripristino automatico solo per errori irrisolti: nessuna richiesta per attesa iniziale, nessuna nuova richiesta causata da contatori storici dopo un frame valido, nessuna ripetizione durante una transazione in corso.
- Residente conserva il riferimento dopo reset Link a transazione completata e forza nuova verifica delle risorse. Trasmissioni interrotte con modifiche richiedono ancora un keyframe.
- Loader 0.7.1 pronto; Pico 0.7.0 immutato, nessun nuovo flash per chi lo usa gia. Test ARM, errori sintetici, multiboot simulato, viewer e mGBA; prestazioni hardware della correzione ancora da misurare. Keyframe completi e costi di cambi scena non eliminati; 10 FPS hardware non garantiti.

## 0.7.0 - Scansione selettiva e recupero su richiesta

- Osservazione read-only delle code DMA3 e sprite BPEI prima dell IRQ originale. Nell overworld: dirty mask e audit progressivo; negli altri callback resta la scansione completa.
- CRC compatti, buffer di compressione riutilizzato e dizionario 32 voci. Risoluzione e colori invariati; limite di 155 parole per intervento conservato.
- Finestra half-duplex dopo END per conferma/richiesta di keyframe; Pico si arma solo dopo END identificato con CRC e rilascia SD a fine finestra. Se il feedback manca rimane il refresh periodico. Percorso elettrico da collaudare.
- Ricezione, decodifica e rendering separati; coda presentazioni limitata. Recupero automatico/manuale, tracce attorno agli errori, fasi della prova e modalita Browser pulita. Opzione B avvia il loader 0.6.0 con lo stesso firmware Pico.
- Test: 6 residente/protocollo, 2 modello PIO, 2 multiboot CDC, 10 viewer/SD; firme e build verificate. In mGBA 92/93 catture per 600 frame (9,16/9,26 FPS), 600 VBlank gioco in entrambe le finestre. Non certifica prestazioni hardware o gameplay/audio.
- Questa consegna non completa tutto il piano: restano commit per risorsa, aggiornamenti piu fini, effetti scanline e renderer UVC autonomo. Nessuna dichiarazione di 10 FPS hardware prima del test.


## Piano prodotto dopo conferma fluidita 0.6.1

- Utente conferma GBA super fluido. Piano unico per stato grafico rapido, risorse versionate, riduzione CPU/byte, recupero, uscita webcam e collaudo integrato.
- Analisi aggiuntiva: transazioni senza cambiamenti mediane 7 interventi, con cambiamenti non-keyframe 21; il costo della scansione completa resta strutturale.
- Nessun codice o binario modificato. Piano in PIANO-PRODOTTO-SMERALDO.md.


## Riscontro hardware pacchetto 0.6.1

- Multiboot unificato in 7,70 s, zero desync/riavvii; streaming nella stessa sessione.
- 886 transazioni valide, 3,559 FPS medi; 446 senza blocchi cambiati. Gap di 53 sequenze per 26,487 s, recupero su keyframe; 52 delta non applicabili e un errore di validazione da diagnosticare.
- Conteggi e lunghezze verificati; 304 pacchetti della coda finale con CRC validi. Evidenza ripulita in test-results/2026-09-11-emerald-v0.6.1. Nessun binario modificato.


## 0.6.1 - Correzione avvio Python portatile

- Aggiunta esplicita della cartella tools al percorso import del launcher: il runtime isolato non aggiunge automaticamente la directory dello script.
- Test diretto dello script con il Python incluso, da cartella con spazi e directory corrente diversa, uscita prima di USB. Il precedente test di import aggiungeva il percorso manualmente e mascherava il difetto.
- Firmware Pico e loader GBA 0.6.0 invariati: nessun nuovo flash necessario.


## 0.6.0 - Avvio unico, cache e misure integrate

- Firmware RP2040 unico CDC CAFE:4024: multiboot master PIO, rilascio bus e ricezione SD PIO/DMA senza cambio UF2. Trasporto PC per il multiboot esistente, moduli vendor invariati.
- Avvio 14 con controllo file, multiboot, viewer e rapporti nella stessa sessione; modalita R per ripresa senza boot.
- Cache di 64 risorse, RAW/RLE/riferimenti e patch di registri/OAM; scanner ARM in IWRAM. Tetto 155 parole per intervento e telemetria, lettura USB separata dal rendering.
- Test software: 5 residente/protocollo, 10 viewer/SD, 2 multiboot CDC/PIO; verifiche UF2 e portabilita. mGBA circa 6,47 FPS statico, 3,68 con input direzionale e 600/600 VBlank. Non prova prestazioni hardware o intera partita.
- Target 10 FPS non raggiunto: code di copie del gioco, commit basato sulle risorse e UVC restano aperti.


## Riscontro hardware 0.5.1 e piano streaming/firmware unico

- Utente conferma GBA fluido e assenza di nero persistente nelle transizioni provate. 261 frame validi, 1,537 FPS fra primo e ultimo, nessun errore CRC o sequenza.
- Analizzati limiti scheduler, distribuzione byte e coda USB. Piano per aggiornamenti grafici fini, riuso risorse e firmware unico multiboot/video.
- Solo documentazione ed evidenze selezionate; nessun sorgente, binario o versione firmware modificato.


## 0.5.1 - Priorita al gioco e recupero del flusso

- Test: 4 residente/protocollo, 9 SD/HTTP; mGBA 600/600 VBlank statico e con input direzionale, circa 2,49 catture/s statico dopo warmup. Non misura diretta della fluidita hardware.

- Registrate due prove hardware 0.5.0: cattura dalla cartuccia riuscita, 517 frame, rallentamento percepito e nero persistente dopo transizioni.
- Residente a lavoro limitato: massimo 64 blocchi confrontati e un blocco trasmesso per IRQ; rinvio fuori VBlank o a callback molto tardivo. Non implica permanenza completa entro VBlank.
- Snapshot raccolto su piu fotogrammi: meno blocchi lunghi del gioco, ma streaming piu lento e possibili incoerenze transitorie durante movimento/cambi scena.
- Decoder riallinea i pacchetti a qualsiasi bit, con validazione CRC e compatibilita 0.5.0. La perdita di allineamento e un ipotesi supportata dai sintomi, non dimostrata dai vecchi log.
- Conservata coda USB di 64 KiB locale per diagnosi; Pico 0.4.0 e cavo invariati. Nuovo loader 0.5.1, nessun binario pubblicato sovrascritto.


## 0.5.0 - Primo residente sperimentale Smeraldo italiano

- Loader BPEI con controllo CRC del bootstrap, residente IRQ e sender IWRAM. Nessuna modifica alla ROM; cavo e Pico SD 0.4.0 invariati.
- Esportazione dei soli blocchi grafici cambiati, CRC dei pacchetti, transazioni complete e recupero tramite keyframe. Renderer mGBA portatile incluso: non richiede ROM commerciali sul PC.
- Avvii 12/13, istruzioni PROVA-SMERALDO.md, rapporti e anteprima locale. Nessuna UVC reale o riproduzione completa degli effetti per scanline.
- Banco homebrew 0.4.2: confronto a blocchi e CRC sul payload codificato, riduzione copie e lavoro rispetto a 0.4.1.
- Verifiche software: 9 test SD, 3 test residente/protocollo; avvio mGBA e 90/90 immagini esatte nella sequenza provata. Campo statico emulato: 9,46 catture/s e 56,74 VBlank gioco/s. Hardware e intera partita non certificati.


## Piano prestazioni e Smeraldo

- Analizzati costi CPU, delta penalizzante nello scorrimento e budget del sender. Definito PIANO-10FPS-SMERALDO.md con priorita, criteri di verifica e integrazione grafica BPEI. Nessun software o firmware modificato.


## Riscontro hardware 0.4.1

- 732 frame senza errori; scene FAST 0/1/2 a 4,05/3,01/1,93 FPS. Preparazione CPU dominante sulla scena 0 (circa 242 ms contro 4,33 ms TX). Firmware invariato, target FPS aperto.


## 0.4.1 - Sender ottimizzato e delta video

- Routine ARM srotolata FAST, BASE conserva il sender 0.4.0; Pico invariato.
- Ridotte divisioni nella scena, compressione XOR/RLE con keyframe ogni 10 frame e recupero dopo perdita.
- Header protetto esteso: scena, modalita e tempi GBA di rendering/copia/CRC/codec e trasmissione precedente.
- Verifica ARM dei pixel e delle due routine, compatibilita 0.4.0 e recupero delta. Prestazioni hardware e Smeraldo ancora da implementare/verificare.


## Riscontro hardware 0.4.0

- Verificati 332 frame consecutivi senza errori; RAW 102229 B/s e 1,33 FPS, fase RLE prolungata 3,55 FPS. Obiettivo 5-10 FPS ancora aperto; firmware invariato.

## 0.4.0 - Video su protocollo software SC/SD

- Nuovo sender GBA GPIO in IWRAM e ricevitore Pico passivo PIO/DMA, stesso cavo e orientamento; supera il vincolo strutturale di una parola utile per ciclo multiplayer. Banda effettiva ancora da verificare.
- Video completo 240x160 letto da VRAM, RLE16 lossless con fallback RAW, CRC32 pixel e CRC16 header. Tre scene, controlli RAW e impulsi piu lenti.
- Visualizzatore browser locale via driver CDC Windows, FPS di frame nuovi verificati e registri automatici. Nessuna cartuccia o webcam UVC in questo banco.
- Test ARM del sender GPIO e dei pixel, decoder con errori e pipeline HTTP simulata; nessuna dichiarazione di 5-10 FPS reali prima del collaudo.


## Studio video offline (firmware invariato)

- Valutata distinzione segnale LCD / dati grafici esportati. Ricostruzione PC ammessa nel prototipo, UVC autonomo resta requisito finale.
- Aggiunto studio riproducibile compressione/delta con verifica lossless su schermate homebrew e caso sintetico poco comprimibile. Nessuna previsione FPS sui giochi.


## 0.3.7 - Scansione multiplayer locale

- Timing 125/60/30/10/1 per 20 s, arresto al primo errore e conferma 60 s della fase pulita con velocita misurata migliore.
- Esiti distinguono scansione completa e conferma dopo errore. Sequenza PIO e programma GBA invariati. Hardware PASS: cinque fasi pulite e conferma 60 s a timing 1, 4328,7 B/s.


## 0.3.6 - Misura multiplayer locale sul Pico

- Nuovo firmware Pico SDK/CDC, sequenza PIO master derivata da Celio; verifica locale CRC/pattern/sequenze, due finestre 30 s senza inviare dati grezzi USB.
- Nuovi BAT 8 e 9, caricatore del GBA invariato 0.2.0 via Celio e cambio manuale firmware mantenendo il GBA acceso. Nessuna inversione del cavo.
- Hardware PASS 2026-09-10: 1866,1 e 3719,4 B/s a timing 1000/125, zero errori e pio_fdebug zero. Nuova implementazione validata in due finestre da 30 s, non strumentazione del vecchio binario Celio.


## 0.3.5 - Profilo lato PC e contatori GBA

- Tre finestre da 30 s, contatori seriali GBA gia presenti ora esposti; letture USB e coda del parser misurate tramite wrapper senza modificare vendor o firmware.
- Hardware PASS: 3451,3 B/s, contatori GBA coerenti, coda campionata fino a 20 parole, letture USB circa ogni 10,17 ms. Screenshot completo in 22,26 s. Tempi USB includono attesa, non sono timestamp sul Pico.


## 0.3.4 - Multiplayer esteso a cavo fisso

- Nuovi avvii portatili per scansione da timing 1000 a 1, arresto al primo errore, conferma 60 s e screenshot conservativo.
- Firmware e vendor invariati. Ripristinare Celio prima della prova.
- PASS richiede anche conferma pulita e screenshot senza CRC errati. Test Normal invertito mantenuto come alternativa diagnostica.
- Hardware 2026-09-10: otto fasi pulite, 3451,4 B/s nella conferma di 60 s, screenshot completo in 23,45 s. Plateau da timing 125; nessuna inversione del cavo.


## Riscontro hardware 2026-09-10 (nessun nuovo firmware)

- Normal 0.3.3 confermato in esecuzione su GP3, ma ancora senza header: spostare il ricevitore non ha risolto.
- Archiviato riepilogo dei tre file coerenti, senza identificativi USB del PC. Prossima verifica: orientamento del cavo e percorso fisico del segnale.


## 0.3.3 - Ricezione SD per cavo GBA

- Ricevitore spostato da GP1/SI a GP3/SD, percorso usato dal trasporto multiplayer esistente. Tutti i pin restano ingressi.
- Log 0.3.2: 290664 parole, esattamente una fase completa; campioni registrati nulli e nessun header. Il CRC nullo non indicava integrita.
- Sender invariato. Nuovo percorso da verificare su hardware.


## 0.3.2 — Diagnostica della ricezione

- Ricevitore Pico: contatori grezzi, primi campioni, pin e stato PIO ogni due secondi anche senza BEGIN valido. Nessuna modifica al pilotaggio delle linee.
- Il PC registra e mostra la diagnostica; i messaggi periodici non impediscono il timeout.
- Corretto il cavo nella guida: l'utente conferma di avere sempre usato GBA. Sender GBA 0.3.0 invariato.
- Non dichiarata risolta la mancata ricezione: serve il nuovo rapporto hardware.

## 0.3.1 — Portabilita e repository

- Repository organizzata per aggiornamenti e risultati dei test.
- Runtime Windows e soli moduli Celio necessari inclusi nel pacchetto privato.
- BAT, import Python e collegamenti della documentazione indipendenti dal nome utente e dalla cartella originale.
- Firmware invariati rispetto alla consegna 0.3.0.

## 0.3.0 — Banco seriale normale

- Sender GBA, ricevitore Pico PIO/DMA, raccolta USB CDC.
- Prove da 1 MiB e screenshot a 256 kHz e 2 MHz.
- Verifiche software superate; hardware ancora da collaudare.

## 0.2.0 — Banco multiplayer

- Multiboot diagnostico, misura Celio e screenshot VRAM.
- Hardware collaudato: cinque velocita pulite, 2623,9 B/s massimi e immagine completa.

## 0.1.0 — Webcam USB sintetica

- Firmware Pico UVC 240x160 YUY2 a 10/5 FPS.
- Visualizzazione a 10 FPS e riapertura in Fotocamera confermate dall'utente.
