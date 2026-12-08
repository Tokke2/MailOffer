# CLAUDE.md

Läs och följ **samtliga permanenta hårda regler** i [`AGENTS.md`](./AGENTS.md) samt [`docs/forslagslogg.md`](./docs/forslagslogg.md) innan du ändrar kod eller svarar.

Sammanfattning av stående hårda regler för **E-postofferten (`MailOffer`)**:
0. **Skriv alltid in nya regler på GitHub**: om användaren skriver `- hård regel` eller `regel` ska regeln läggas till i `AGENTS.md`, committas och pushas.
1. **Endast en aktiv branch (`arena/447b9635-mailoffer`) & jobba ALDRIG mot `main`/`master`**, särskilt vid appuppdateringar.
2. **ALDRIG merga (`never merge`)**.
3. **Release alltid uppdaterad + markerad som `Latest` vid varje kodförändring**: räkna upp `BUILD_ID` i `core/version.py` och synka via `python tools/sync_latest_release.py` (appen jämför filer mot `/releases/latest`).
4. **REQ-K4, inga tysta beroende-/gränssnittsbrott & gröna tester/CI krävs innan klar**.
5. **Inget terminalfönster varken vid start eller skanning & starta alltid minimerat**.
6. **Ta bort uppdateringsbackup vid lyckad uppdatering** och **arkivera gårdagens loggar + rensa efter 7 dagar**; håll aktiv `logs/errors.log` där åtgärdade fel tas bort.
7. **Skärmanpassning, maxhöjd vid start, HiDPI-skärpa, egen underflik för profiler, `::ruta::`-val i mall-wizarden samt sorterbara/flyttbara kolumner**.
8. **ALDRIG merga eller skapa PR (`gh pr merge` / `gh pr create`)** – arbetet sker direkt på den aktiva branchen.
9. **EN standardbranch även efter chattbyte** (`arena/447b9635-mailoffer`) – aldrig ny sidobranch per chatt, aldrig `main`.
10. **Autouppdatering kl. 00:00 varje dag**: hittas en ny release installeras den tyst (ingen dialog), backupen tas bort vid lyckad installation och appen startar om tyst; kan stängas av med `auto_midnight_update`.
11. **`::ruta::`-väljaren endast i appar som hade den i `ttk`-versionen** (E-postofferten hade den).
12. **Automatisk omstart efter ALLA uppdateringar** (`auto_restart_after_update`, standard på) – omstart får aldrig stoppas av "stäng till brickan".
13. **Avancerat dagligt loggsystem**: max **3 aktiva loggfiler per dag** (`app.log`, `startup.log`, `errors.log`), rotation till `logs/archive/YYYY-MM-DD/` (aldrig `.log.1`), arkiv raderas efter 7 dagar och `errors.log` håller alla aktiva fel.
14. **Minnesstryktålighet**: release-zip strömmas till disk (aldrig hela filen i RAM), loggläsning är storleksbegränsad och `MemoryError` får aldrig döda insamlingen eller ge tomma felmeddelanden.
15. **Mushjulet får ALDRIG ändra Glastyp** (`::ruta::`) **eller någon annan rullmeny – aldrig, inte ens efter klick eller med listan öppen**; valet görs med klick i listan eller piltangenterna och hjulet scrollar alltid sidan (`ui/wheel_guard.py`, `_is_combo_control`). Övriga värdefält (spinbox/slider/dial) byts bara via klick (inom 1,2 s). **Fokus ger aldrig hjulet rätt** och item-vyer får inte sluka sidans scroll. **Glastyp är förinställd på "Vindruta"** när fältet byggs, efter rensning och vid mallbyte. Mallens platshållare laddas alltid med `keep_unknown=True` – annars raderas `::ruta::` vid mallvalet och offerten visar tom glastyp. Layouten ska vara luftig: inget fält klipps eller trycks ihop. Alla flikar och dialoger skärmpassas via `install_screen_fit(app)` (main.pyw): aldrig större än skärmen, skrollbart innehåll när det inte ryms, och knappraden pinnad utanför skrollen. Ingen `setMinimumSize` över 1024x600.
16. **Minimalt scrollande (hård regel)**: stegrader ①–④ är en rad utan radbrytning och med fast höjd, wizard-ytan har tighta marginaler, `_editor` och mottagarlistan växer med fönstret (`QSizePolicy.Expanding`), och fasta dialoger (adressboken) skärmanpassas via `ui/screen_fit.py: fit_dialog_to_screen` i stället för att öppnas utanför skärmen. Verifieras av `tests/test_wheel_guard_ui.py` och `tests/test_layout_no_scroll.py`.
17. **Autosparat utkast får aldrig tjata** (och när det sparas visas en tyst `💾 Utkast sparat HH:MM` i egen statuswidget som släcks själv, #F15): frågan ställs högst en gång per appkörning, tomt formulär sparar inget utkast och ett väntande utkast blockerar aldrig sändning.
18. **Rådgivande SEND_CHECK-rader är aldrig fel**: `signature_not_configured`, `DNS incomplete` m.fl. loggas i `app.log` men hamnar aldrig i `logs/errors.log`; redan registrerade rådgivningsposter arkiveras och tas bort automatiskt (`purge_advisory_issues`), och en post med både rådgivning och `Traceback` räknas som fel.
19. **10-meddelanderegeln**: skriv alltid ut 10 helt nya, ej återbrukade förslag direkt i chatten var 10:e chattmeddelande och spara i `docs/forslagslogg.md`.
20. **Release-grindar + manifest + självläkning (v5.7)**: `core/release_verify.py` stoppar publicering om kod inte kompilerar, `BUILD_ID` inte matchar, binärer/hemligheter/användardata finns i paketet eller kritiska moduler/importer saknas. `core/release_manifest.py` ger `RELEASE-MANIFEST.json` (SHA-256 per fil) som `extract_update_zip()` verifierar innan något skrivs. Release-noten rensas av `render_release_notes()` (en build-markör, högst 5 historikavsnitt, idempotent). `core/self_heal.py` lagar miljön tyst vid start (kataloger, trasig `email_settings.json`, loggar, uppdateringscache ≤ 512 MB / 7 dagar) och kastar aldrig vidare fel. Testbrus (simulerade fel i `tests/`) räknas aldrig som driftfel.

## Personuppgifter, README och användardata (hård regel)
- Release-sidan (`tools/build_release_notes.py`) och `README.md` är **korta** och innehåller **inga personuppgifter**: inget personnamn, ingen e-postadress, inget Swish-nummer, ingen PayPal/Ko-fi-profil.
- Copyright finns i `LICENSE`, `core/version.py` och donationsdialogen (som är orörd).
- `find_email_leaks()` stoppar en release med riktiga e-postadresser; dokumentationsadresser (`example.com`, `example.se`, `*.test`) är OK.
- `core/user_data_guard.py` garanterar att en uppdatering aldrig skriver över sparade uppgifter: bild före, kontroll efter, återställning + rollback vid avvikelse. Adresslistor, `Mallar/`, `.data/`, `logs/` och JSON/inställningar följer aldrig med i git eller release-paketet.
- PIN-skydd (F42): `core/addressbook_pin.py` – add/delete kräver PIN när admin satt en; aldrig klartext, aldrig i loggen, väntetid efter 5 fel. Läsning/användning är alltid fri. PDF-export (F43) via `core/contact_pdf.py`, helt lokalt.

## 20. HÅRD REGEL – Felloggen ska alltid gå att öppna, och uppdateringen får aldrig fastna

- **"Öppna samlad fellogg" får aldrig svara "kunde inte öppna".** Felloggen
  (`logs/errors.log`) sammanställs av en bakgrundstråd som håller låset
  `logs/errors.lock`. Ett anrop från UI-tråden i samma sekund krockade förr
  med sin egen bakgrundstråd (`BlockingIOError`) och appen påstod att
  behörigheter eller diskutrymme var slut. Nu gäller: `collect_errors()`
  kastar aldrig, saknad `logs/` och saknad `errors.log` skapas, och
  knappen **visar innehållet i appens loggruta** även om filen inte kan
  öppnas externt. `_explorer()` faller tillbaka på `QDesktopServices` när
  `os.startfile`/`xdg-open` misslyckas. Låset får aldrig bli en dörr som
  slår igen för användaren – registrera aldrig ett driftfel för det.
- **En funnen uppdatering får aldrig ligga kvar oinstallerad i tyst läge.**
  När en release väl är hittad (även via tyst 12-timmars-autosökning) ska
  frågan visas så snart fönstret syns – exakt **en gång per release**
  (`_pending_update_prompted`), aldrig medan appen ligger i trayen.
  En ny release nollställer flaggan så att frågan kan ställas igen.
- **Byggstämpeln är sanningen om vad som körs.** Rapporterar appen en
  äldre `BUILD_ID` efter en installation är det ett fel som ska undersökas
  – aldrig förklaras bort med "samma version".

