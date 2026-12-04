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
