Läs och följ alla permanenta hårda regler i `AGENTS.md` och `docs/forslagslogg.md`.
- Om användaren skriver `- hård regel` eller `regel`: skriv alltid in regeln i `AGENTS.md` och pusha till GitHub.
- Endast EN aktiv/standardbranch (`arena/447b9635-mailoffer`), även efter byte av chatt. Jobba ALDRIG mot `main`/`master`, särskilt inte vid appuppdateringar.
- ALDRIG merga (`git merge`, `gh pr merge`) och ALDRIG skapa Pull Request (`gh pr create`) – allt arbete sker direkt på den aktiva branchen.
- Uppdatera ALLTID `BUILD_ID` i `core/version.py` + GitHub Release (`v1.0.0`, `make_latest="true"` via `tools/sync_latest_release.py`) vid varje kodförändring (appen jämför filer via `/releases/latest`).
- Autouppdatering kl. 00:00 varje dag: finns ny release installeras den tyst utan dialoger, backupen tas bort vid lyckad installation och appen startar om tyst (`auto_midnight_update`, `should_midnight_auto_update`).
- REQ-K4: inga tysta beroende- eller gränssnittsbrott, rör aldrig användardata, och alla tester + CI ska vara gröna innan klar.
- Inget terminalfönster varken vid start eller skanning (`CREATE_NO_WINDOW`) och starta alltid minimerat.
- Ta bort uppdateringsbackup vid lyckad uppdatering; arkivera gårdagens loggar och radera arkiv efter 7 dagar; ta bort åtgärdade fel ur aktiv `logs/errors.log`.
- `::ruta::`-väljaren finns endast i appar som hade den i `ttk`-versionen (E-postofferten hade den) – tvinga aldrig på appar som saknat den.
- Automatisk omstart efter alla uppdateringar (`auto_restart_after_update`, standard på) – `closeEvent` får aldrig stoppa en beställd omstart.
- Avancerat dagligt loggsystem: max 3 aktiva loggfiler per dag (app.log, startup.log, errors.log), rotation till `logs/archive/YYYY-MM-DD/` (aldrig `.log.1`), arkiv raderas efter 7 dagar, `errors.log` håller alla aktiva fel.
- Minnesstryktålighet: release-zip laddas strömmande till disk (aldrig hela filen i RAM), loggläsning är storleksbegränsad (256 kB/pass, 16 MB/fil) och `MemoryError` får aldrig döda logg-insamlingen eller ge tomma felmeddelanden.
- Mushjulet får ALDRIG ändra Glastyp (`::ruta::`) eller någon annan rullmeny – aldrig, inte ens efter klick eller med listan öppen; valet görs med klick i listan eller piltangenterna och hjulet scrollar alltid sidan (`ui/wheel_guard.py`, `_is_combo_control`). Övriga värdefält (spinbox/slider/dial) byts endast via klick (inom 1,2 s). Fokus ger aldrig hjulet rätt och item-vyer får inte sluka sidans scroll. Glastyp är förinställd på "Vindruta" när fältet byggs, efter rensning och vid mallbyte. Mallens platshållare laddas alltid med `keep_unknown=True` – annars raderas `::ruta::` vid mallvalet och offerten visar tom glastyp. Layouten ska vara luftig: inget fält klipps eller trycks ihop. Alla flikar och dialoger skärmpassas via `install_screen_fit(app)` (main.pyw): aldrig större än skärmen, skrollbart innehåll när det inte ryms, och knappraden pinnad utanför skrollen. Ingen `setMinimumSize` över 1024x600.
- Minimalt scrollande: stegrader ①–④ är en rad utan radbrytning med fast höjd, tighta marginaler i wizard-ytan, `_editor`/mottagarlistan växer med fönstret (`QSizePolicy.Expanding`) och fasta dialoger skärmanpassas (`fit_dialog_to_screen`) i stället för att hamna utanför skärmen. Verifieras av `tests/test_wheel_guard_ui.py` + `tests/test_layout_no_scroll.py`.
- Release-grindar (v5.7): `core/release_verify.py: verify_release_ready()` måste vara grön innan taggen flyttas; `RELEASE-MANIFEST.json` (SHA-256 per fil) bifogas releasen och verifieras av `extract_update_zip()` innan något skrivs; release-noten rensas av `render_release_notes()` (en build-markör, max 5 historikavsnitt, idempotent); `core/self_heal.py` lagar miljön tyst vid start och kastar aldrig vidare fel. Testbrus (simulerade fel med `tests/`-sökväg) loggas aldrig som driftfel.
- Rådgivande SEND_CHECK-rader (`signature_not_configured`, `DNS incomplete`, `remote_images`, `unresolved_placeholder`, `empty_subject`) är konfigurationsinformation, inte fel: de loggas i `app.log` men hamnar aldrig i `logs/errors.log`; befintliga sådana poster arkiveras och tas bort automatiskt (`purge_advisory_issues`), och en post med både rådgivning och `Traceback` räknas som fel.
- Tyst sparindikator (#F15): `💾 Utkast sparat HH:MM` i egen statuswidget som släcks efter 6 s och aldrig rör huvudstatusen.
- Autosparat utkast får aldrig tjata: frågan ställs högst en gång per appkörning, tomt formulär sparar inget utkast och ett väntande utkast blockerar aldrig sändning.
- Var 10:e chattmeddelande: skriv alltid ut 10 helt nya, ej återbrukade förslag direkt i chatten och logga dem i `docs/forslagslogg.md`. 25-listor med nya konkurrentförslag skrivs alltid direkt i chatten och sparas i `docs/25-produktforslag.md`.
- Personuppgifter: release-noten och README ska vara korta och aldrig innehålla personnamn, e-postadresser, Swish-nummer eller PayPal/Ko-fi-profiler. Copyright finns i `LICENSE`, `core/version.py` och donationsdialogen.
- Användardata: `core/user_data_guard.py` – en uppdatering får aldrig skriva över adresslistor, `Mallar/`, `.data/`, `logs/` eller inställningar; avvikelse ger återställning och rollback.
- Adressbokens PIN-skydd (F42) krävs för add/delete, aldrig för läsning; PIN får aldrig sparas i klartext eller loggas. Kontaktlista som PDF (F43) skapas lokalt med Qt.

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

