# Adapter Diku Modificato (`kind: dikumod`)

Legge e scrive i file dati di Diku Modificato (un Diku molto modificato) con `adapters/dikumod/src/pachimudeditor_adapter_dikumod/dikumod_lib` (vedi il suo README e
[formato Diku Modificato](../formats/dikumod.md), scritto leggendo il caricatore del gioco).

```yaml
webeditor_worlds:
  - {id: dikumod, kind: dikumod, name: "Diku Modificato", path: ../dikumod/lib, params: {data_prefix: miomondo}}   # sola lettura
  - {id: dikumod-rw, kind: dikumod, path: ../dikumod/lib, params: {data_prefix: miomondo}, read_only: false}     # scrittura abilitata
```

**Diku Modificato o `diku_classic`?** Esistono due modi di leggere un Diku: questo adapter dedicato (`kind: dikumod`: override per-vnum,
script, gilde, record corrotti ripristinabili, scrittura a conservazione di byte) e l'esempio `diku_classic.yaml` del
[mapping generico](mapping.md) (`kind: mapping`: il Diku classico "un file per tipo" descritto in YAML, senza questi extra).

L'adapter considera **solo DikuMod1** (cartella `../dikumod`); la variante `dikumod2` non e' piu' considerata ne' testata
(il codice che la riconosce resta, ma non ha dati di prova). Il **prefisso dei file dati** e' per default `dikumoddata` (`dikumoddata.wld`, `.mob`, `.obj`, `.zon`, `.shp`, `.gui`) e si cambia con `params.data_prefix`
(facoltativo; solo lettere, cifre, `_` e `-`, nessun percorso):

```yaml
  - {id: miomondo, kind: dikumod, path: /percorso/miomondo/lib, params: {data_prefix: miomondo}}   # miomondo.wld, miomondo.mob, ...
```

Se i file non si trovano l'errore e' `nessun file <prefisso>.wld in <cartella>: imposta params.data_prefix`.

`path` = la cartella `lib/` (con `<prefisso>.wld`) o la sua radice. `params.variant` (`dikumod`|`dikumod2`) e' facoltativo e
informativo e **non piu' considerato**: nei dati di DikuMod1 vale `dikumod` (se manca diventa `dikumod2` quando esistono `<prefisso>.gui` o override `rooms/`).

`params.rent_vnum` (`signed`|`unsigned`, default `signed`): il rent dei giocatori salva il vnum degli oggetti in `item_number`, uno `sh_int` (max 32767) nel gioco non modificato.
Con un gioco compilato con `item_number` `ush_int` (max 65535) impostare `unsigned`: l'editor legge e scrive il rent come il gioco e accetta oggetti fino a 65535
(nei dati reali ce ne sono 19 oltre 32767). Con `signed` un oggetto oltre 32767 e' rifiutato (`worldplayers.invalid_value`, `vnum`, `range`) perche' il gioco lo perderebbe. Il modulo live segnala
`vnum_not_saveable` oltre il limite compilato (`-DLIVECTL_RENT_VNUM_MAX=65535` con la patch).

### Maestri (procedure speciali, sola lettura)

I dati non hanno un flag «maestro»: il gioco assegna per vnum una **procedura speciale in C** nella tabella `specials[]` di
`assign_mobiles()` in `src/spec_assign.c` (`{ 30, MageGuildMaster }, ...`). L'editor la legge in **sola lettura** (nulla si
compila ne' si esegue): toglie commenti e blocchi `#if 0`, ignora le righe malformate e la tabella delle stanze, con un vnum
doppio vale l'ultima assegnazione e un vnum negativo chiude la tabella, come nel C. Il file e' cercato in `params.spec_assign`
(percorso **assoluto**) oppure in `<radice>/src/spec_assign.c`, dove la radice e' il genitore di `lib/`; massimo 1 MiB, riletto
solo se cambiano data o dimensione.

- Se il file c'e': `extra.specProc` (sola lettura, nome della procedura o `null`) e `isTrainer` nel mob; il filtro `GET /api/mobs?trainer=true|false` e la
  colonna «Insegna» funzionano. Un `extra.specProc` rimandato in un PUT e' ignorato (la procedura sta nel C).
- Se manca (o e' illeggibile/troppo grande/binario): nessun errore all'avvio, `isTrainer` e' un campo non supportato (`isTrainer: null`),
  il filtro `trainer` e' ignorato e la UI non lo mostra; `pachimudeditor worlds check` lo segnala con un avviso `spec_assign_missing`.

Contano come «insegna» le procedure che rispondono a `practice`/`practise` e/o `gain`: `MageGuildMaster`, `ClericGuildMaster`,
`ThiefGuildMaster`, `WarriorGuildMaster` (`src/spec_procs.c`) e, in `src/spec_procs2.c` (comandi 164/170/243), `DruidGuildMaster`, `monk_master`,
`barbarian_guildmaster`, `RangerGuildmaster`, `PsiGuildmaster`, `PaladinGuildmaster`, `mage_specialist_guildmaster`. `MonkChallenger` (sfidanti) no.
`PlayersGuildMaster` (`gilde.c`, gilde dei giocatori) non conta. L'elenco sta in un posto solo, `TEACHING_PROCS` in
`adapters/dikumod/src/pachimudeditor_adapter_dikumod/specials.py`: per riallinearlo cercare in `spec_procs*.c` le procedure che trattano
`CMD_GAIN`/`CMD_PRACTICE`/`CMD_PRACTISE`. Nei dati reali le voci `*GuildMaster` sono 26.

**`read_only` vale `true` se non e' scritto** (unico kind con questo default; `read_only: false` e' l'abilitazione esplicita).
Motivo: i file monolitici sono fragili. `dikumoddata.mob`/`.obj` sono letti dal gioco **per offset di byte** raccolti all'avvio
(`generate_indices`) e cercati con una ricerca **binaria**: modificarli a gioco acceso lo rompe, e un file non in ordine di
vnum o senza `%%` finale fa fallire il caricamento. Una scrittura riscrive per intero il file toccato (1,4 MB il `.wld`) in
modo atomico (temporaneo + `os.replace`), con **un solo `asyncio.Lock`** per adapter (una scrittura puo' toccare piu' file:
uscite entranti, negozio, script) e cache per file invalidata da `(mtime, size)`; gli elementi non toccati restano byte per
byte. Fermare il gioco, scrivere, riavviare.

## Convenzioni di `id`

| Risorsa | `id` | Note |
|---|---|---|
| zona | **posizione** nel `dikumoddata.zon` (`id == vnum == indice`) | il numero `#N` non e' univoco (138 e 151 doppi): e' in `extra.numRaw`. Eliminare una zona fa scalare gli id successivi |
| stanza, mob, oggetto | `vnum` | `zoneId` e' **derivato**: la prima zona con `top >= vnum` (un `zoneId` diverso nel body e' 422 `dikumod.zone_derived`) |
| uscita | `vnum_stanza * 10 + direzione` | |
| extra description di stanza | `vnum_stanza * 1000 + posizione` | togliere una voce fa scalare le successive |
| comando di reset | posizione tra i comandi (commenti e righe vuote esclusi) = `orderIndex` | |

Range di zona: una zona ha solo `top`; `bottomVnum` e' **derivato** (`top` della precedente + 1; 0 per la prima). Una zona
che non possiede vnum (suo `top` uguale a quello della precedente) mostra `0-0`. Quindi `bottomVnum` non e' modificabile (422
`dikumod.zone_bottom_derived`), cambiare `topVnum` sposterebbe contenuto fra zone vicine (409 `dikumod.zone_range_has_content` se c'e'
contenuto nell'intervallo, 422 `dikumod.zone_top_order` se esce dall'ordine dei `top`) e **una zona nuova si aggiunge in coda**
(`bottomVnum` deve essere `top` dell'ultima + 1; senza range nasce vuota). `next_zone_vnum` restituisce `(vnum = numero di zone,
bottom = top dell'ultima + 1)`.

Precedenza dei file per-vnum (in lettura **e in scrittura**): `rooms/<vnum>` > `dikumoddata.wld`, `objects/<vnum>` > `dikumoddata.obj`,
`zones/<n>.zon` > comandi di `dikumoddata.zon` (l'indice `n` e' quello di posizione). Il nome del file e' l'identita' (l'header `#N`
e' ignorato, in `objects/40022` e' `#3099`). Un'entita' con file per-vnum non cambia vnum (422 `dikumod.override_vnum_locked`);
eliminarla toglie anche il file. Nomi non interamente numerici (`40033~`) sono ignorati. Vnum doppi nei file (stanza 6542, mob
3703 16053 19208 21356, oggetti 16056 16207 21361): l'API ne mostra uno (stanza: l'ultimo come il loader; mob/oggetti: il primo)
con `extra.warning`.

## Mapping nel nucleo e in `extra`

- **Zona**: `name`, `topVnum`, `bottomVnum` (derivato), `lifespanMinutes`, `resetMode` (bit 2 -> ALWAYS, bit 1 -> EMPTY, altrimenti
  NEVER). Neutri e **ignorati in scrittura**: `builder` (""), `minLevel`/`maxLevel` (1), `enabled` (sempre `true`: Diku Modificato non ha il
  concetto). `extra`: `numRaw` (`#N`, scrivibile), `resetModeRaw` (bit 4/8/16/32 compresi, scrivibile), `index`, `topRaw`, `hasEnd`
  (manca la `S` finale: la riscrittura la aggiunge), `override` (nome di `zones/<n>.zon`).
- **Stanza**: nome, descrizione, `flags` (26 bit, nomi `dikumodRoomFlags`), `sectorType` approssimato (8 aria -> FLYING, 10/11/12 ->
  FIELD/FOREST/CITY), `healRate`/`manaRate`/`clanId`/`owner` neutri (valori diversi: 422 `dikumod.field_unsupported`). `extra`: `sector`
  (settore vero 0-12, autoritativo), `tele {time,target,mask,count}`, `river {speed,dir}` (scritto solo con settore 7 o 9), `moblim`
  (solo con flag `tunnel`), `light {night,day}` (blocco `L`), `zoneIgnored`, `source` (`main`/`override`).
  **Uscite**: `doorFlag` NONE/CLOSABLE/PICKPROOF da `ISDOOR`/`PICKPROOF`; `keyVnum` (`<= 0` = nessuna: il valore `0` e' "senza
  chiave" in 1587 uscite); `isOpen`/`isLocked` dal comando `D` della zona se c'e', altrimenti dai bit `CLOSED`/`LOCKED` (la scrittura
  aggiorna i bit **e** i `D` esistenti; il reset forza `ISDOOR`); `targetRoomId` e' null se la stanza non esiste. `extra`: `exitInfo`
  (bit grezzi: secret, notbash, climb, male, nolookt, noknock, invis...), `openCmd`, `dState`.
- **Mob**: `keywords`, descrizioni, `level`, `flags` (32 bit `act`), `alignment`, `gold`, `sex` (0 neutro, 1 maschio, 2 femmina;
  `Sex.BOTH` non esiste: 422), `raceId` (nome minuscolo della tabella `race.h`; `null` = il mob non ha il campo razza), `thac0` e
  `armorClass` = i valori del file (nel gioco `hitroll = 20 - thac0`, `armor = 10 * ac`), `damage*` = `XdY+Z`, hp: tipo `S` = dado
  del file, tipi `A/N/B/L` = `level d8 + bonus` (i dadi sono derivati: cambiarli senza coerenza e' 422 `dikumod.hp_not_dice`; un mob
  nuovo e' `N` se i dadi sono `level d8`, altrimenti `S`), `experience` = XP che il gioco assegna
  (`S`: il campo del file; `A/N/B/L`: `DetermineExp` con la media degli hp se il campo e' `>= 0`, altrimenti il campo
  cambiato di segno; esclusi i ritocchi per `wimpy`/`aggressive`). Scrivendo `experience` in un mob `A/N/B/L` il file riceve
  l'esperienza fissa (negativa); il campo grezzo resta in `extra.expRaw`. Campi senza equivalente (`classId`, `debuffSkillId`, `shopId`, `questIds`, `isBanker`, `teaches*`):
  solo il valore neutro. `extra`: `kind` (`S A N B L`), `multiAttack`, `affectedBy` (nomi `dikumodAffectFlags`), `position`, `defaultPos`
  (indici `dikumodPosition`), `sexCode` (grezzo, sola lettura: 3..5 = sesso + 3 con le maschere), `immune`/`mImmune`/`susc` (nomi
  `dikumodImmuneFlags`; impostarle promuove il codice sesso a 3..5, l'unico in cui il gioco le legge), `sound`/`distantSound` (tipo `L`),
  `expRaw`, **`shop`** (negozio di `dikumoddata.shp` con `keeper == vnum`: `{tag, producing[5], profitBuy, profitSell, types[5],
  messages{noSuchItem1.. messageSell}, temper1/2, withWho, room, open1/close1/open2/close2}` o `null`; creato/aggiornato/tolto da qui,
  segue il mob se cambia vnum e va via se il mob e' eliminato), **`script`** (`{name, text}` da `scripts.dat` + `scripts/<Nome>`; `null`
  toglie la riga di `scripts.dat`), `trailing` (dati dopo l'ultimo campo, ignorati dal gioco).
- **Oggetto**: `keywords`, `shortDescription`, `longDescription` (la descrizione a terra), `actionDescription`, `objectType` (tipi senza
  equivalente -> OTHER, il vero e' in `extra.typeRaw`), `weight`, `cost`, `rent` (= `cost_per_day`), `value0..3`, `extraFlags`/`wearFlags`
  (nomi `dikumodExtraFlags`/`dikumodWearFlags`), `affects` dizionario `{nome_apply: somma}`. `extra`: `typeRaw`, **`affects`** = lista ordinata
  `[{location,name,modifier}]` (max 5, lo stesso apply puo' ripetersi: prevale sul dizionario se inviata), `extraDescs`, `forbiddenWear
  {toChar,toRoom}` (blocco `P`), `source`.
- **Reset**: `M` arg1 mob, arg2 max, arg3 stanza (nessun "max in stanza": `arg4` e' ignorato); `O` oggetto/max/stanza/**`arg4` = max in
  stanza** (sempre 5 numeri in scrittura); `G` oggetto/max; `E` oggetto/max + `argStr` slot (`dikumodWearPos`, anche numerico); `P` oggetto/max/
  contenitore; `D` stanza/direzione + `argStr` OPEN/CLOSED/LOCKED; `C` (7) mob/max/bit act; `H` (8) e `F` (9) tipo/valore (tipo 7 = vnum
  di mob); `Z` (10) zona/flag. `max` 0 = nessun limite (come nel gioco). `ifValue` e' l'intero del file, `comment` il commento della riga
  (`; testo`, troncato a 78 caratteri: `fgets(buf, 80)`). Sostituire lo script riusa i comandi invariati (stessi byte) e conserva
  commenti/righe vuote solo se lo script non cambia; se la zona ha `zones/<n>.zon` la scrittura va li'.
- Un patch applica solo i campi **diversi** dal valore corrente: rimandare il DTO letto (`extra` compreso) non cambia nemmeno un byte e
  non riscrive il file. I testi sono mostrati senza il `\n` finale che il gioco richiede (lo riaggiunge la scrittura). Chiavi di `extra`
  sconosciute: 422 `dikumod.extra_unknown`; flag sconosciuti: 422 `dikumod.unknown_flag` (i bit senza nome si chiamano `bitN`).

## Record corrotti e diagnostica

I 33 mob corrotti dei dati reali (dado malformato, record troncato, `~` mancante, numero o lettera tipo corrotti) compaiono in lista e in
`GET /mobs/{vnum}` con nome/descrizione ricavati dal testo e `extra = {corrupted: true, warning: <motivo>, line, raw: <testo del record>}`;
`PUT`/`DELETE` rispondono 409 `dikumod.record_corrupted` e la riscrittura del file li conserva identici. Idem per un negozio troncato
(ignorato dall'API ma conservato) e una zona illeggibile (`zones` con `extra.corrupted`). I `Diagnostic` della libreria (anche gli avvisi:
settore fuori tabella della stanza 13798, comandi di zona con argomenti mancanti, commenti oltre 79 caratteri, vnum doppi) non hanno
ancora un endpoint dedicato.

## Integrita' e vincoli del gioco

Vnum univoci (409 `*.vnum_taken`) e nel range della zona indicata (422 `dikumod.vnum_out_of_range`); cambio vnum/eliminazione bloccati se usati da
comandi di reset (anche `C` e `H`/`F` di tipo 7 per i mob) o, per gli oggetti, come chiave di uscita; il cambio vnum di una stanza aggiorna le
uscite che la raggiungono e i suoi `D`, eliminarla azzera le uscite entranti e toglie i suoi `D`; validazione dei reset con
`rules.validate_script`. Scrittura: `~` nei testi (non c'e' escape), righe di un record `.mob`/`.obj` che iniziano per `#` o `%%` (anche come
frammento da 81 caratteri: `fgets(buf, 82)`) -> 422 `dikumod.unsafe_text`, nessun byte scritto. I record dei file indicizzati restano **in
ordine di vnum** (ricerca binaria del gioco) e il file finisce con `%%`.
Le righe che iniziano per `#` sono invece **ammesse** in nome/descrizione di stanze e zone: `.wld` e `.zon` non sono indicizzati per riga
(`boot_world`/`boot_zones` leggono in sequenza con `fread_string`) e il test di round trip lo verifica. Un carattere non
rappresentabile in `latin-1` (emoji, `€`) -> 422 `dikumod.unencodable_text`, prima di scrivere il primo file.

## Meta e capability

`enums()` = le sette enum standard (con `zoneCommandType` esteso a 0-5 e 7-10) + tabelle `dikumodRoomFlags`, `dikumodExitFlags`, `dikumodActFlags`,
`dikumodAffectFlags`, `dikumodImmuneFlags`, `dikumodExtraFlags`, `dikumodWearFlags`, `dikumodTeleFlags`, `dikumodZoneResetBits`, `dikumodSector`, `dikumodItemType`,
`dikumodPosition`, `dikumodApplyType`, `dikumodWearPos`, `dikumodRace`, `dikumodLiquid`, `dikumodDoorState`, `dikumodMobKind` (flag: `value` = bit; tipi: indice).
`races()` = le 85 razze di `race.h`, `classes()` vuota. Capability: solo `supportsResetScripts` e `supportsExtraDescriptions`.

## Giocatori

Capability `supportsPlayerRecords` e `supportsPlayerInventory` (lettura, SDK 1.3), `supportsPlayerWrite` e `supportsPlayerInventoryWrite` (scrittura, SDK 1.4;
[contratto](../backend/contract-players-files.md)). **Un mondo `read_only` (il default del kind) non scrive nulla**: le scritture rispondono 409 `world.read_only`. Fonti dentro `lib/`:

- `players/<nome>.dat`: un `char_file_u` da **3036 byte** per giocatore (build `EMANUELE`; non esiste una tabella indice, l'elenco e'
  la cartella). Ammessi solo i nomi `[a-z][a-z0-9_-]{0,19}.dat`: `*.dat~`, backup, maiuscole e nomi con percorso sono ignorati;
- `rent/<nome>`: 40 byte di testata + `number` x 592 byte per oggetto (`number` 0..200, verificato prima di leggere).

Il layout e' letto con `struct` little-endian a offset espliciti (mai `struct` nativo), verificati compilando la struct di `structs.h` con g++ e sulle
fixture sintetiche; vedi [formato](../formats/dikumod.md#9-file-giocatore-e-rent). Mappatura: `iClass` (bitmask) -> classi (`Warrior / Thief` per i multiclasse) e livello =
massimo tra le classi accese; `race` -> `races()` (indice fuori tabella: `extra.raceRaw`, razza nulla); `gold` = monete portate; `load_room` >= 0 ->
`roomVnum` (-1 nessuna, -2 rent automatico: `details.autoRent`); `last_logon`, `played`; abilita' (`skills[350]`) ed effetti (`affected[40]`) come tabelle (la tabella
dei nomi delle abilita' non e' inclusa: si mostra il numero); inventario con `wearpos` -> slot di `dikumodWearPos`, `depth` = annidamento, nome
dal file con `known`/tipo dal prototipo del mondo (vnum inesistente: `known: false`). `hasPassword` e' vero se il campo `pwd` non e' vuoto: il valore
non viene mai letto oltre questo controllo, ne' restituito o loggato.

Robustezza: file di dimensione diversa da 3036 -> riga con `problem: bad_size`; symlink che risolve fuori da `players/` o `rent/` -> `outside_dir`; non regolare
-> `not_regular`; rent troncato / `number` > 200 / byte in eccesso / proprietario diverso dal giocatore (il gioco in quel caso scarta gli oggetti) ->
`problem` dell'inventario con gli oggetti leggibili. Nessuna eccezione verso il client.

### Canale live (SDK 1.5)

Con `params.live` il mondo dichiara `supportsLive` e usa il modulo `livectl` del gioco (profilo: [canale live](dikumod-live.md); rotte: [contratto](../backend/contract-live.md)):

```yaml
params:
  live: {socket: /percorso/assoluto/livectl.sock, token_env: DIKUMOD_LIVE_TOKEN, timeout_ms: 3000, enabled: true}
```

Il socket e' **assoluto** (max 107 byte), `token_env` e' il **nome** della variabile d'ambiente con il token (mai nel yaml; di norma nel `.env`). All'avvio si segnalano solo parametri incoerenti: il canale e' opzionale e si riprova a ogni richiesta, quindi un MUD spento non impedisce l'avvio.
Effetti sui giocatori su file: `online` diventa vero/falso (anche per un link caduto, `extra.liveState`), `GET /api/world/players/status` dice `serverRunning: true` con `detection: live`, e scrivere su file un giocatore connesso richiede `confirmServerRunning`.
Le scritture live richiedono anche `read_only: false` (che per dikumod va scritto esplicitamente).

**Inventario live.** Con `params.live` il mondo dichiara anche `supportsLiveInventory`; la feature `inventory` del modulo C (`player.inventory`, `obj.get`, `obj.set`, `obj.remove`, vedi [inventario e oggetti istanza](dikumod-live.md#inventario-e-oggetti-istanza))
si legge da `GET /api/world/live/status` (`features`). Per un giocatore connesso il dialogo mostra l'inventario dal gioco (aggiungi, rimuovi, modifica l'oggetto istanza) invece del rent su file. Se il canale non risponde si torna al file.
L'inventario **su file** salva il vnum in uno `short`: un vnum > 32767 e' rifiutato con 422 `worldplayers.invalid_value` (`field=vnum`, `reason=range`, `max=32767`) e un messaggio che spiega il limite; nei dati reali 19 oggetti ne sono oltre.

### Scrittura (SDK 1.4)

Il writer (`dikumod_lib/players_write.py`, solo byte in memoria) parte dai **byte attuali** del file e sovrascrive solo i campi richiesti con gli stessi
offset del parser: nessuna modifica = file identico, e tutto cio' che l'editor non conosce (padding, puntatori `next`, `talks`, `abilities.extra`, i byte dopo il NUL
dei campi char, la **password**) resta com'e'. Il valore invariato non si valida (esistono file reali con maschere di classe fuori dall'intervallo di gioco e titoli da 80 byte
pieni). Ogni scrittura: lock unico dell'adapter, `revision` (SHA-256 troncato dei byte, senza la password), copia nascosta `.<file>.bak` (una generazione; stessi permessi del file, perche' il
giocatore contiene l'hash della password) e `atomic_write_bytes`.

- **Campi** (`PlayersInfo.detailFields` con `readOnly: false`): tutti quelli del `char_file_u` tranne password, nome (e' l'identita' del file) e livello (derivato da `levels`);
  `autoRent` e' derivato da `loadRoom` (-2) e sola lettura. Validazione: tipo (nessun bool/float/stringa al posto di un intero), intervallo del tipo C (`abilities` e `hitroll/damroll`
  sbyte, punti int16, oro/banca/esp int32 con oro e banca >= 0, `levels` 0..255, `classMask` 0..2047, `sex` 0..2, `race` nella tabella `race.h`), lunghezze dei campi char
  (`title` 79, `alias` 29, `description` 239, `extraStr` 254 caratteri), latin-1, nessun carattere di controllo (la tab si': il lettore la conserva; a capo no, il lettore li scarta, quindi il testo e' su una riga),
  flag per nome (i bit senza nome restano), date ISO 8601 (`birth`, `lastLogon`; null = 0). Tabelle: `skills` (indice 0..349 senza duplicati, byte 0..255; le voci non elencate dal lettore
  perche' `learned == 0 e flags == 0` restano) e `affects` (al massimo 40, compattati).
  I valori di `levels`/`classMask` non sono verificati tra loro (la coerenza e' dell'utente).
- **Oro**: se `gold` cambia, `gold_left` del rent (se esiste, coerente e del proprietario giusto) viene allineato (scrittura separata con il suo `.bak` nascosto): al boot `update_obj_file`
  confronta `total_cost * giorni` con `gold_left` e azzera chi non puo' pagare.
- **Oggetti**: creati dal prototipo con i valori di `read_object` appena caricato (`value`, `extra_flags`, `weight`, nomi, fino a 5 effetti; `timer` 0, `bitvector` 0, effetti non usati 0;
  stringhe tagliate a 127/127/255 caratteri). Solo prototipi che esistono nel mondo e con vnum <= 32767 (`item_number` e' `sh_int`). Come il gioco (`obj_store_to_char`): un solo oggetto per
  slot (409 `slot_taken`), mai equipaggiato **e** contenuto (`slot_in_container`), un oggetto in un contenitore va subito dopo l'ultimo contenuto di quel contenitore con `depth` + 1 (massimo 60), il
  contenitore deve essere un oggetto il cui prototipo e' di tipo `container` (altrimenti i figli resterebbero orfani: `container_invalid`), al massimo 200 oggetti. Non si controlla la compatibilita'
  tra l'oggetto e lo slot (`wear_flags`): il gioco equipaggia qualunque cosa.
  Togliere un oggetto toglie anche il suo contenuto. Lo slot si cambia solo agli oggetti di primo livello.
- **Rent (testata)**: un file assente o vuoto diventa una testata nuova (`owner` = nome del personaggio, `gold_left` = oro, `total_cost` 100 come il minimo di `recep_offer`, `last_update` = adesso, `minimum_stay` 0);
  uno esistente conserva testata e byte di `owner` (anche i residui dopo il NUL) tranne `number` (ricalcolato) e `total_cost`, che aumenta/diminuisce del costo giornaliero (`rent` del prototipo, se >= 0) degli oggetti
  aggiunti/tolti. Un rent incoerente (troncato, `number` > 200, byte in eccesso) o di un altro proprietario **non si modifica** (409 `file_unwritable`): il gioco, al boot, fa `assert(0)` se `owner` non coincide col nome.
- **Il backup e il boot del gioco**: il gioco legge ogni file non nascosto di `players/` (`db.c` all'avvio, `update_obj_file`) come un giocatore; per questo il backup si chiama `players/.<nome>.dat.bak` (e `rent/.<nome>.bak`): inizia con `.` e il gioco lo salta.

**Server acceso.** Su disco non esiste un elenco dei connessi (il gioco riscrive il record con `fopen("r+b")`, non atomico): il giocatore e'
sempre `online: null` e il frontend mostra l'avviso generico «il server potrebbe essere in esecuzione». In piu' `GET /api/world/players/status`
cerca un processo dello stesso utente con **cwd = `lib/`** (il server fa `chdir` nella cartella dati) e socket aperti: se c'e', `serverRunning: true`
e il banner lo dice; altrimenti `null` (non rilevabile: altro utente, altra macchina, niente `/proc`). Non blocca mai la lettura; per le **scritture** `serverRunning: true` richiede `confirmServerRunning: true` (409 `worldplayers.server_running` altrimenti), e il gioco puo' comunque riscrivere il file del giocatore connesso (ultima scrittura vince).

## Limiti noti

- Il loader C del gioco vede **90 zone** nel file originale (431 comandi `O` a 4 numeri gli fanno fondere tre coppie di zone): l'adapter
  usa le 93 intese e gli indici di posizione, che dopo la prima zona fusa non coincidono con quelli del gioco (rilevante per `Z` e
  `zones/<n>.zon`). Riscrivere una zona porta le sue `O` a 5 numeri; le zone non toccate restano identiche.
- Non gestiti: gilde (`dikumoddata.gui`, `gilde/`), `world/<vnum>` (binari), `mobiles/`, `dikumoddata2/3/4.*` e `.err` dell'editor Windows, mob di tipo
  `D`, linguaggio degli script (solo il testo), `R` (non implementato dal loader). Nessuna transazione tra piu' file; modifiche esterne
  concorrenti non sono rilevate fino alla scrittura successiva.
- `enabled`, `builder`, livelli di zona e `healRate`/`manaRate`/`clanId`/`owner` non esistono in Diku Modificato.

## Cosa informa l'adapter `mapping` generico (YAML, task separato)

Da questo lavoro (non implementato qui): (1) la **grammatica a campi con condizioni** su un valore gia' letto (`sector == -1`, `tele_mask &
2`, `sector in {7,9}`, `flags & 256`, `gold == -1`, `sex in 3..5`, lettera tipo) e liste di sezioni con tag e sentinella e' esattamente cio'
che fanno `parser.py`/`writer.py` (`cscan.CScan` e' il candidato per le primitive dichiarative `string~`, `int`, `flags|`, `dice`); (2) i
**terminatori e i confini dei record per file** (`%%`, `$~`, `S`, `#vnum` a inizio riga) e l'**indicizzazione per offset con ricerca
binaria** (i file devono restare ordinati, `ensure_terminator`); (3) i **ganci in codice** che il YAML non esprime: zona dal vnum per
intervallo di `top` (id = posizione), trasformazioni (`hp = level d8 + bonus`, `exp` negativa, sesso + maschere), join fra file (negozio per
keeper, script, override per-vnum con precedenza in lettura e scrittura), loader tollerante con `Raw` + diagnostica, writer a conservazione
byte, e le regole di integrita' (`rules.validate_script` esteso ai comandi 7-10); (4) le **estensioni dei DTO** gia' fatte qui (`ifValue`,
`comment`, `commandType` intero, `extra` su uscite e reset) e le tabelle per mondo in `enums()` (`dikumod*`/`rom*`), che il mapping generico
dovra' poter dichiarare; (5) il default `read_only: true` per i MUD a file monolitico, da esporre come campo del YAML di mappatura.

## Descrittori delle chiavi di `extra` e dei campi non supportati

`describe()` non dichiara solo i campi del DTO ma anche cio' che il form deve sapere del mondo (il frontend non ha tabelle per tipo di mondo):

- `FieldDescriptor.unsupported`: il mondo non ha il campo (lettura neutra, scrittura solo del valore neutro); implica `readOnly`.
  `readOnly` marca anche i campi derivati (Diku Modificato: `zone.bottomVnum`).
- `ResourceInfo.extraFields[]` (`ExtraFieldDescriptor`): una voce per chiave di `extra` emessa: `name`, `labelKey` (`extra.labels.<name>`,
  traduzione lato frontend, ripiego sul nome), `type` (`text|number|boolean|flags|enum|select|json`; `flags` = lista di nomi, `enum` =
  nome dell'opzione, `select` = valore/indice), `enum` (lista di `GET /api/meta/enums`), `readOnly`, `nullable`, `group`
  (`diagnostic` = `corrupted`/`warning`/`line`/`raw`: mai nel form, il frontend ne ricava il banner e rende il record di sola lettura).
- `ResourceInfo.createAtEnd` (zone): le zone nuove si aggiungono solo in coda, il range di partenza e' calcolato.
- Pachimud: tutto vuoto. BasedMud/Diku Modificato: tabelle in `pachimudeditor_adapter_<kind>/fields.py`. Mapping: ricavate dalla mappatura
  (`EntityMapper.extra_descriptors()`: campi del record non mappati; `unsupported_names()`: campi `const`/senza `from`).
- Gli helper sono in `common/adapters/describe.py` (`xf`, `diagnostic`, `finish_resource`). I test `tests/{dikumod,basedmud,mapping}/test_describe*`
  confrontano le chiavi dichiarate con quelle emesse sui dati reali (`tests/support/describe_check.py`), cosi' non possono divergere.
