# Förslagslogg – 10 nya förslag var 10:e chattmeddelande (ej återbrukade)

Denna logg säkerställer att varje ny 10-punktslista som presenteras var 10:e chattmeddelande består av **10 helt nya, konkreta förbättringsförslag** för **E-postofferten** som **aldrig återbrukar**:
1. tidigare visade förslag i denna logg, eller
2. någon av de 50 punkterna i `docs/25-produktforslag.md` (Omgång 1 & Omgång 2) eller `docs/VAD-SAKNAS.md`.

---

## Omgång 1 (`#F01`–`#F10`) – 2026-11-24

1. **`#F01` – Kundunik Swish-QR för handpenning i HTML-offert (`::swish_qr::`)**: Platshållare som bäddar in en kundspecifik Swish-QR för bokningsavgift/handpenning märkt med ärende- eller offertnummer, helt lokalt utan extern betallänksavgift.
2. **`#F02` – "Använd som förlaga" direkt från Skicka-historik**: Högerklicksval på tidigare utskick i *Skicka-historik* som klonar mall, ifyllda fältvärden (t.ex. bilmodell/ruta) och mottagarval till ett nytt utskick med ett klick.
3. **`#F03` – Brådskandeväljare (*Normal / Express 24h / Akut stillestånd*)**: Valfri prio-nivå i Steg 1 som automatiskt lägger till rätt språkprefix (`[AKUT]` för SV, `[URGENT]` för EN) i ämnesraden och sätter standardiserad `Importance`-header.
4. **`#F04` – Utskriftsredo A4-offertkort (PDF) som valbar bilaga**: Kryssruta som utöver mejltexten genererar och bifogar ett stilrent lokalt PDF-offertblad med avsändarprofilens logotyp, specifikationer och datum.
5. **`#F05` – Automatisk bilagenamns-städare vid utskick (`IMG_4821.jpg` → `XC60-ABC123-vindruta-1.jpg`)**: Döp om kamerans generiska filnamn i själva utskicket utifrån ifylld modell/regnr/ruta medan originalfilerna på datorn förblir orörda.
6. **`#F06` – Tillbehörs- och kalibreringschecklista styrd av vald ruta (`::ruta::`)**: När t.ex. *Vindruta* väljs visas snabba kryssval för *Regnsensor, Kamera/ADAS-fäste, Värmeslingor, Akustikglas, Solkant och List/clips* som infogas strukturerat på rätt språk.
7. **`#F07` – Tidsbokningsförslag med `.ics`-kalenderfil i kundofferten**: Välj 1–3 lediga verkstadstider så bifogas en standardiserad `.ics`-fil som kunden kan spara direkt i sin kalender.
8. **`#F08` – Kontrastkontroll för mörkt läge i HTML-mallar och signaturer**: Förhandsvarning om text- eller logotypfärger i en HTML-mall ger för låg kontrast när mottagaren läser mejlet i Outlook/Apple Mail Dark Mode.
9. **`#F09` – Tillfälliga bockrutor för att hoppa över enskild kontakt i en grupp**: Avmarkera snabbt 1–2 mottagare ur en vald grupp inför ett specifikt utskick utan att ändra den sparade gruppens medlemslista.
10. **`#F10` – Lokal månadsöversikt per glastyp, bilmodell och avsändarprofil**: Sammanställning ur den lokala historiken över vanligaste glastyperna, språken och profilerna med export till CSV/HTML.

> **Not om luckan:** Omgång 2–8 visades i chatten innan loggningen kom igång och finns därför inte ordagrant här. Deras id (`#F11`–`#F20`) är **reserverade och får aldrig återanvändas**. Från och med Omgång 9 loggas varje lista direkt.

## Omgång 9 (`#F21`–`#F30`) – 2026-11-24

1. **`#F21` – Svarstid i båda tidszonerna**: När ett leverantörssvar registreras visas "svarade 08:12 din tid · 09:12 deras tid" så att uppföljning sker vid rätt klockslag utan att räkna om tidszon manuellt.
2. **`#F22` – Utgångsvarning för gamla utkast**: Ett utkast som legat oskickat längre än valfritt antal timmar (t.ex. 48 h) får en diskret markeringsrad "priset kan ha ändrats sedan " + tidpunkt, aldrig en blockerande dialog.
3. **`#F23` – Lokal leverantörssvarsinkorg**: Släpp in mottagna `.eml`-svar i en tabell per ärende med kolumnerna leverantör, pris, leveranstid och svarstid, helt utan server eller konto.
4. **`#F24` – Ångra i kontaktboken (30 s)**: Den senaste lokala ändringen av en kontakt kan ångras direkt från statusfältet, så ett felklick i adressboken aldrig kräver manuell återställning från backup.
5. **`#F25` – Mallhälsokort (offline mall-lint)**: Varje mall får en badge som varnar för platshållare utan testvärde, dubbla engelskmarkeringar eller oanvända `[en]`-block innan mallen används i ett skarpt utskick.
6. **`#F26` – Fönsterläge per skärmuppsättning**: Appen minns storlek och placering separat för t.ex. verkstadsdatorn med två skärmar och laptopen utan, så fönstret aldrig hamnar utanför skärmen vid urkoppling.
7. **`#F27` – Lokal utskickskö ("skicka senare")**: Utskick kan läggas i en kö med önskad tid och skickas när appen är igång och datorn är vaken – helt utan schemaläggningstjänst eller autostart-tvång.
8. **`#F28` – Rad-för-rad-diff mellan mallversioner**: Versionshanteraren kan visa exakt vilka rader som ändrades mellan två sparade versioner av samma mall, i stället för att bara lista datum och storlek.
9. **`#F29` – "Kopiera som tabellrad"**: Ett klick kopierar ifyllda fältvärden (ämne, modell, regnr, ruta, mottagare) som en tabbseparerad rad redo att klistras in i verkstadens eget kalkylark.
10. **`#F30` – Påminnelse om ny build legat ospårad**: Om en nyare build funnits tillgänglig i mer än 14 dagar utan att appen uppdaterats visas en diskret rad i Om-dialogen med vad som förbättrats – ingen popup, ingen tvångsuppdatering.

## Omgång 10 (`#F31`–`#F40`) – 2026-11-24

1. **`#F31` – "Vad ändrades?"-panel i uppdateringsdialogen**: Innan en ny build installeras visas de 3–5 punkter som faktiskt ändrats, lästa ur releasens manifest/not, i stället för enbart versionsnummer.
2. **`#F32` – Egen kontrollsummering av utskicket**: En kort SHA-256-rad per skickat ärende (ämne + bilagor) sparas lokalt, så att man i efterhand kan bevisa exakt vilka filer som gick ut vid ett givet tillfälle.
3. **`#F33` – Leverantörssvars-påminnelse utan server**: Efter valfritt antal timmar utan svar på en förfrågan markeras raden i Skicka-historik med "väntar på svar sedan …", utan push-notiser eller molnkonto.
4. **`#F34` – Lokal reservdelsöversättning för DE/PL/LT-ordlistor**: Ett litet ordlistepaket per språk med granskningsläge där nya ord läggs till direkt från förhandsgranskningen, sparat lokalt under `Mallar/ordlistor/`.
5. **`#F35` – "Skuggläge" för att testa en ny mall på historiska ärenden**: Välj ett tidigare ärende och se hur mallen skulle ha sett ut med dess värden, innan mallen tas i skarp drift.
6. **`#F36` – Fältvärdes-historik per platshållare**: När `::modell::` fylls i föreslås de senaste 10 värdena för just den mallen, med frekvens så att vanligaste modellen hamnar överst.
7. **`#F37` – Tyst kontroll av skrivbehörighet före utskick**: Om mallen eller ärendemappen ligger på en nätverksenhet som tappat anslutningen visas en rad i statusfältet innan sändning, i stället för ett misslyckat utskick.
8. **`#F38` – Export/import av enbart inställningar (utan kontakter)**: Ett litet `.json`-paket med profil-, mall- och utskicksinställningar för att flytta upplägget till en annan dator utan att röra adressboken.
9. **`#F39` – Lokal "senast fungerade konfiguration"-återställning**: Om SMTP-inställningarna slutar fungera kan de senaste fungerande värdena återställas med ett klick, med lösenordet fortsatt utanför loggarna.
10. **`#F40` – Summering av releasens innehåll i appens Om-dialog**: Om-dialogen visar antal filer, paketstorlek och manifestets build-id, så att en installation kan jämföras mot release-sidan utan att ladda ner något.

## Omgång 11 (`#F41`–`#F50`) – 2026-11-24

1. **`#F41` – "Uppdatera utan att röra något"-rapport**: Efter en uppdatering visas en kort kvitto-rad i statusfältet: `218 filer uppdaterade · 0 sparade uppgifter ändrade`, läst ur `user_data_guard`-kontrollen.
2. **`#F42` – Låst adressboksläge**: Ett reglage i Kontakter som gör adresslistan skrivskyddad (bara läsning) under t.ex. en utbildningsdag, med tydlig rad i statusfältet i stället för dialoger.
3. **`#F43` – Export av adressboken som läsbar PDF (lokalt)**: Tryckvänlig kontaktlista per kategori för pärmen i verkstaden, genererad helt lokalt utan molntjänst.
4. **`#F44` – Automatisk kontroll att inga privata adresser följer med i release**: Knapp i Om-dialogen som kör samma e-postgrind som CI (`find_email_leaks`) mot den egna appmappen innan man publicerar.
5. **`#F45` – "Visa vad som skickas"-förhandslista för release**: Lista över exakt vilka filer som ingår i paketet, med storlek och kategori, innan uppdateringen installeras.
6. **`#F46` – Tyst mapphälsokontroll för nätverksmappar**: Om `Mallar/` eller ärendemappen ligger på en nätverksenhet som tappat kontakten visas en rad i statusfältet innan ett utskick i stället för ett felmeddelande efteråt.
7. **`#F47` – Tidsstämplad återställningspunkt för hela profilen**: En kopia av inställningar + kontakter + mallar med datum i namnet, skapad med ett klick före en större ändring, med återställning från samma dialog.
8. **`#F48` – Skrivskyddad "read-only"-start för support**: Startflagga som öppnar appen utan att kunna spara något, så en supportperson kan titta på inställningar och loggar utan att riskera data.
9. **`#F49` – Diff mellan två säkerhetskopior**: Jämför två lokala backupfiler och visa vilka kontakter/mallar som tillkommit eller ändrats sedan den äldre kopian.
10. **`#F50` – Kvitto på att mallmappen är intakt**: Efter uppdatering jämförs `Mallar/` mot en sparad checksumme-lista och visar "orörd sedan <datum>" i fliken Mallar.

## Omgång 12 (`#F51`–`#F60`) – 2026-11-24

Ingen av punkterna nedan finns i `docs/25-produktforslag.md` (`#N01`–`#N75`, inkl. de dolda delarna i Omgång 2) eller tidigare omgångar här. Flera bygger vidare på det pågående layout- och skärmpassningsarbetet.

1. **`#F51` – Textskala 85–150 % för hela appen**: Ett reglage i *Inställningar → System* som skalar alla flikar och dialoger utan att något klipps, sparat per dator. Löser samma problem som skärmpassningen men åt andra hållet – på en 4K-skärm blir 10,5 pt för litet, på en gammal verkstadslaptop för stort.
2. **`#F52` – Sökfält i Inställningar**: En ruta överst i Inställningar som filtrerar fram rätt underflik och rad (`smtp`, `signatur`, `backup`), i stället för att leta bland fyra underflikar med dussintals fält.
3. **`#F53` – Platshållar-räknare i Steg 1 (`3 av 5 ifyllda`)**: En rad ovanför fälten som visar hur många av mallens platshållare som är ifyllda, med de återstående listade. Fångar ofyllda `::ruta::`/`::regnr::` innan förhandsgranskningen, inte efter.
4. **`#F54` – Favoritmallar (★) överst i mallväljaren**: Stjärnmärk de 3–5 mallar verkstaden faktiskt använder och få dem överst i rullgardinsmenyn, per avsändarprofil, i stället för att skrolla i en alfabetisk lista.
5. **`#F55` – Levande bilagsmätare (`4,2 MB av 25 MB`)**: Totalstorleken för alla bilagor visas hela tiden i Steg 2 och blir gul/röd när den närmar sig gränsen, så att ett för stort utskick inte upptäcks först vid sändning.
6. **`#F56` – "Kopiera hela utskicket som text"**: Ett klick kopierar ämne, mottagare och färdig brödtext till urklipp, för att klistra in i ett annat system eller en webbshop utan att först spara en fil.
7. **`#F57` – Anteckning per kontakt**: Ett fritt anteckningsfält i kontaktredigeringen (`Ring alltid innan order`, `Svarar bara före 14`) som visas som rad i adressboken och som verktygstips i mottagarlistan vid utskick.
8. **`#F58` – Kontaktens historik i kontaktredigeringen**: Längst ned i kontaktkortet visas de senaste utskicken till just den adressen med datum och svarstid, så att man ser om leverantören brukar svara innan man skickar en påminnelse.
9. **`#F59` – Läsbara namn på alla ikonknappar**: Varje knapp som bara visar en symbol (🔄, 📋, ⚙) får ett `accessibleName`, ett verktygstips och en text för skärmläsare, så att appen går att använda med NVDA/Narrator och inte bara med mus.
10. **`#F60` – Ämnesförslag från tidigare utskick**: När ämnesfältet fokuseras visas de senaste 10 ämnesraderna som förslag, så att en återkommande förfrågan får samma formulering som förra gången utan att skrivas om.

## Tillägg `#F61`–`#F65` – beställda direkt i chatten (2026-11-24)

`#F61`–`#F65` kom som egna önskemål mellan omgångarna. De står därför som
punktlista utanför tio-grupperna (regeln om tio nya per omgång gäller fortfarande),
och Omgång 13 börjar på `#F67`.

- **`#F61` – "Kopiera dagens loggar" i Loggar-fliken**: En knapp kopierar **alla dagens loggrader och ingenting annat** – `app.log`, `startup.log`, `errors.log` samt rader som redan roterats till `logs/archive/<dagens datum>/` – till urklipp med rubriker, filstorlek, version och bygg-id. Rader från tidigare dygn filtreras bort. (Urvalet för `errors.log` ändrades i `#F66`: hela felloggen följer med, eftersom den bara innehåller ej åtgärdade fel – se nedan.) En andra knapp maskerar e-postadresser (`***@domän`) före kopiering, och `Ctrl+Shift+C` gör samma sak på Loggar-fliken.

- **`#F62` – Omstart efter uppdatering och autostart som bevisar sig själva**: Uppdateringen är bara klar när den nya koden faktiskt kör. Appen skriver ett kvitto före omstarten, jämför det vid nästa start mot den build som ligger på disk och loggar uttryckligen om det blev rätt – plus en hjärtpuls som en liten övervakare (`tools/relaunch_watch.py`) använder för att starta appen om ersättaren aldrig kommer upp. Startkedjan har fyra reservvägar (wscript med full sökväg, wscript via PATH, `pythonw`, `sys.executable`). Autostarten kan nu **testas på riktigt**: knappen "Testa autostart nu…" kör exakt det registrerade kommandot med `--autostart-probe` och kräver ett kvitto tillbaka, i stället för att bara titta i registret.

- **`#F63` – Luftigare layout utan att något hamnar utanför skärmen**: All luft mellan rader, kort och fält kommer nu från **en** skala (`ui/spacing.py`) i stället för lösa siffror utspridda i fönstret och stilmallen. Skalan har tre nivåer – kompakt, normal och luftig – och nivån väljs automatiskt av fönsterstorlek och textskala: en liten skärm eller stor text (≥125 %) får kompakt, en stor skärm med normal text får luftig. Inställningen **Luftig layout** stänger av hela skalan utan omstart, och skickaflödet förblir alltid kompakt så att det aldrig tvingar fram scroll.

- **`#F64` – Massutskick utan platshållare, i etapper enligt webhotellets gräns**: Ett brev som informationsbrevet om elarbeten – bara ämne och brödtext, inga `::platshållare::` – går nu att skicka till en hel adresslista där varje mottagare får ett eget mejl med profilens avsändaradress och signatur. Gränsen ligger i avsändarprofilen (**Gräns per timme / per dygn / väntetid mellan etapper**): med 420 unika adresser och 300/timme skickas 300 direkt och resten automatiskt när timmen gått. Kön sparas i `.data/mass-mail-queue.json` och fortsätter även om appen stängs, kan pausas, tömmas eller skickas vidare manuellt, och innehåller aldrig lösenord. Ett exempelbrev utan fält finns i `Mallar/`.

- **`#F65` – Luftig adressbok som använder skärmen + mallar bundna till profilen**: Adressboken öppnas nu stor (96 % av skärmen), går att maximera och har tre paneler – kategorier, kontakter och en detaljpanel för den markerade kontakten med `Lägg till i To`, `Redigera` och `Ta bort` – så att den tomma ytan blir innehåll i stället. Marginaler och radavstånd kommer från avståndsskalan (#F63). Dessutom kan en avsändarprofil bindas till sina mallar: **Inställningar → Mallar för profilen** (eller `🔗 Välj mallar …`). Bundna mallar är de enda som syns när profilen är vald, steg ① visar `🔗 Mallen hör till: …` och steg ④ varnar om mallen och profilen inte hör ihop – sändningen stoppas av förhandskontrollen, så fel brev kan inte gå ut av misstag.

### Status efter BUILD 2026102406 (2026-11-24)

Alla tio punkterna i Omgång 12 är byggda, plus `#F24` och `#F38` från tidigare omgångar samt `#F61`–`#F65` som beställdes direkt i chatten. `tools/check_suggestions_status.py` svarar **16 byggda · 0 öppna**.

| Id | Byggt i | Var |
|---|---|---|
| `#F51` | `2026102394` | textskalan i `ui/styles.py` |
| `#F52` | `2026102403` | sökfält i Inställningar |
| `#F53` | tidigare | `_update_ph_status` |
| `#F54` | `2026102404` | `core/favorite_templates.py` + ★ i mallväljaren |
| `#F55` | `2026102404` | `_attachment_size_label` i Steg 2 |
| `#F56` | `2026102404` | `_copy_compose_as_text` |
| `#F57` | `2026102404` | `Contact.note` + kolumn + verktygstips |
| `#F58` | `2026102404` | `core/contact_history.py` + `_build_history_box` |
| `#F59` | `2026102404` | `accessibleName`/`Description` på ikonknappar |
| `#F60` | `2026102404` | `core/subject_suggestions.py` + completer på ämnesfältet |
| `#F24` | `2026102404` | `core/undo_slot.py` + "↩️ Ångra" i adressboken |
| `#F38` | `2026102404` | `core/settings_transfer.py` + kort i Inställningar |
| `#F61` | `2026102405` | `core/log_copy.py` + "📋 Kopiera dagens loggar" i Loggar-fliken |
| `#F62` | `2026102406` | `core/relaunch.py` + `core/autostart_probe.py` + `tools/relaunch_watch.py` |
| `#F63` | `2026102409` | `ui/spacing.py` + `ui/styles.py` + `_apply_air_spacing` |
| `#F64` | `2026102410` | `core/mail_quota.py` + `core/mass_mail_queue.py` + steg ④ |
| `#F65` | `2026102411` | `script/recipients.py` (adressboken) + `core/template_bindings.py` |

### Tillägg `#F66` – beställd direkt i chatten (2026-11-24)

- **`#F66` – Loggdisciplin som bevisar sig: dagens loggar + alla öppna fel i urklipp, lagad autostart och synlig startkedja**: Fyra saker som hör ihop, för att felsökningen ska gå snabbt och för att en trasig uppdatering ska synas direkt.
  1. **Felet `isAncestorOf(QFormLayout)` är borta.** `_apply_air_spacing` skickar in **layouter** till `_in_send_flow`, men `QWidget.isAncestorOf` kräver en widget. Nu frågas layoutens ägande widget (`parentWidget()`) och typen kontrolleras före anropet. Följden var större än felraden: undantaget avbröt hela luftberäkningen, så formulärraderna fick aldrig sin luft och felet upprepades vid varje storleksändring – därav 18 förekomster.
  2. **Kopieringen byter urval.** `📋 Kopiera dagens loggar` lägger fortfarande bara **dagens** `app.log`/`startup.log`-rader i urklipp, men tar nu med **hela felloggen**: alla kvarvarande, ej åtgärdade fel, oavsett vilken dag de först sågs. Åtgärdade fel rensas automatiskt ur `errors.log` och följer därför aldrig med. Texten avslutas med `SAMMANFATTNING` (antal filer och öppna fel), felloggen inleds med `[Alla N öppna fel är med …]`, och statusraden säger `N öppna fel med (alla, oavsett datum)`.
  3. **Autostart och omstart bevisar sig.** `core/desktop_startup.ensure_autostart()` verifierar vid varje start att autostartposten pekar på filer som finns och registrerar om den när den inte gör det – Windows egna blockeringar rapporteras som `blocked` och kringgås aldrig. `core/relaunch.launch_chain_report()`/`log_launch_chain()` skriver `STARTKEDJA …` till `logs/startup.log` vid start och före varje omstart, och räknar kedjan som trasig om `main.pyw` saknas (tidigare såg en sådan installation "frisk" ut, eftersom kommandona gick att bygga ändå).
  4. **Loggarna ligger kvar direkt i `logs/`** – `app.log`, `startup.log`, `errors.log` (max 3 aktiva filer) – och bara arkiverat material hamnar i `logs/archive/YYYY-MM-DD/`, som rensas efter 7 dagar.
  5. **Hängande Windows-tester fälls i stället för att väntas på.** Windows-jobbet stod i sex timmar utan att säga vilket test som hängde. Nu har varje testfil en tidsgräns (`WINDOWS_TEST_TIMEOUT_S`), stack-dump via `faulthandler` efter `WINDOWS_STACK_DUMP_S`, `::error title=TIMEOUT` med sista utskriften och `timeout-minutes: 45` på jobbet. Varje test skriver en `[TEST] <id>`-markör före sig, så timeouten namnger **exakt** vilket test som hängde – första körningen med skyddet pekade ut `test_wizard_ui.py`, andra exakt `test_partial_update_does_not_restart`: ett test som öppnade en riktig modal (`UpdateFailureDialog.exec()`) medan fönstret var dolt och därför blockerade hela sviten i 15 minuter. Testet patchas nu på rätt väg, och dialogen öppnas aldrig modalt i ett dolt fönster.

| Id | Byggt i | Var |
|---|---|---|
| `#F66` | `2026102417` | `core/log_copy.py`, `core/desktop_startup.py`, `core/relaunch.py`, `ui/main_window.py`, `main.pyw` |

Nästa förslagsomgång blir `#F67`–`#F76` – helt nya punkter, och `tools/check_suggestions_status.py` ska köras först.
