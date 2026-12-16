# AGENTS.md – Permanenta hårda projektregler för E-postofferten (MailOffer)

Denna fil ligger i repots rot som gemensam sanningskälla för alla kodagenter och nya chattsessioner i **E-postofferten (`Tokke2/MailOffer`)**. Reglerna är anpassade specifikt efter E-postoffertens arkitektur och flöden.

---

## 0. HÅRD REGEL – Skriv alltid in nya regler på GitHub vid `- hård regel` eller `regel`
- Varje gång användaren skriver **`- hård regel`** eller **`regel`** i chatten ska den nya regeln **alltid skrivas in i `AGENTS.md`** (och synkas till `CLAUDE.md` samt `.github/copilot-instructions.md`), committas och pushas till den aktiva branchen på GitHub.

## 1. HÅRD REGEL – Endast EN aktiv branch kvar & jobba ALDRIG mot `main`/`master`
- Arbeta, committa, pusha och publicera releaser **endast** mot sessionens enda aktiva arbetsbranch (`arena/447b9635-mailoffer`). Skapa eller lämna aldrig kvar sidobrancher.
- **Jobba aldrig mot `main` eller `master`**, särskilt inte vid appuppdateringar: både `core/github_update.py` och `tools/sync_latest_release.py` ska hårt avvisa referenser till `main` och `master`.

## 2. HÅRD REGEL – ALDRIG merga (`never merge`)
- Kör **aldrig** `git merge` eller `gh pr merge` under några omständigheter.

## 3. HÅRD REGEL – Uppdatera ALLTID GitHub Release + markera som `Latest` vid kodförändring (filjämförelse i appen)
- Appens inbyggda uppdaterare (`core/github_update.py`) hämtar `https://api.github.com/repos/Tokke2/MailOffer/releases/latest` över HTTPS och **jämför både `BUILD_ID` och varje appfils SHA-256 (`compare_release_files`)** mot installerade filer på disken.
- Vid **varje kodförändring**:
  1. Räkna upp `BUILD_ID` i `core/version.py` (behåll `__version__ = "1.0.0"` tills användaren uttryckligen begär ändrat versionsnummer).
  2. Verifiera att samtliga tester och CI-jobb är gröna.
  3. Flytta release-taggen (`v1.0.0`) till den nya commit-SHA:n och publicera releasen med **`make_latest="true"`**, `draft=false`, `prerelease=false` via:
     ```bash
     python tools/sync_latest_release.py --note "- Kort sammanfattning av ändringen"
     ```
  4. GitHub Actions-jobbet `sync-latest-release` i `.github/workflows/tests.yml` kör dessutom synkningen automatiskt efter varje grön push.

## 4. HÅRD REGEL – REQ-K4, inga tysta beroende-/gränssnittsbrott & testkrav innan klar
- **REQ-K4 (kompatibilitets-, dataskydds- och kvalitetskontrakt anpassat för E-postofferten)**:
  - Användardata (`Mallar/`, `email_settings.json`, `contacts.json`, `.data/sent_history.json`, utkast och signaturbilder) får **aldrig** skrivas över eller raderas vid uppdatering eller kodändring.
  - **Inga tysta beroende- eller gränssnittsbrott**: ändra aldrig publika funktionssignaturer, sparade JSON-format eller paket i `requirements.txt` utan explicit bakåtkompatibilitet.
  - **Testkrav innan klar**: alla Python-källfiler ska kompilera (`validate_python_sources`), samtliga enhetstester ska passera lokalt och samtliga GitHub Actions-jobb (`unittest`, `windows-startup-syntax`, `desktop-portability`, `sync-latest-release`) ska vara verifierat gröna innan uppgiften rapporteras klar.

## 5. HÅRD REGEL – Inget terminalfönster (varken vid start eller skanning) & starta alltid minimerat
- På Windows startas appen via `Starta EmailApp.vbs` med datorns befintliga system-Python (`pythonw.exe`) utan konsolfönster (`shell.Run(..., 0, True)`), och **inga medföljande `.exe`/`.dll`/`.msi`-binärer** får finnas.
- Samtliga underprocesser vid paketkontroll, sändnings-/DNS-kontroll och Thunderbird-skanning ska köras med `CREATE_NO_WINDOW` / `SW_HIDE` (`core/process_utils.py:quiet_process_options`) så att **inget terminalfönster blinkar till** varken vid start eller skanning.
- Appen **startar alltid minimerat** (`main.pyw`: dold till systemfältet när brickan finns, annars `showMinimized()` i aktivitetsfältet).

## 6. HÅRD REGEL – Ta bort uppdateringsbackup vid lyckad uppdatering
- Före filkopiering skapas en lösenordsfri rollback-backup i `.data/pre_update_backups/pre-update-*.zip`.
- När uppdateringen **och** efterkontrollen (`compare_release_files`) lyckas helt utan fel raderas `.data/pre_update_backups/` och `.data/update_cache/` automatiskt (`cleanup_pre_update_backups`).

## 7. HÅRD REGEL – Dagsarkivering, 7-dagars loggrensning + app-logg & aktiv fellogg där åtgärdade fel tas bort
- **App-logg**: i `logs/` och vyn *Dagens logg* visas endast dagens aktiva loggposter. Gårdagens och äldre loggar komprimeras och arkiveras verifierat i `logs/archive/YYYY-MM-DD/` och **raderas automatiskt efter 7 dagar** (`RETENTION_DAYS = 7` via `prune_archived_logs`).
- **Komplett aktiv fellogg (`logs/errors.log`)**: samlar alla aktiva, ej åtgärdade fel. När ett fel blir åtgärdat (automatiskt verifierat eller markerat via `✅ Rensa åtgärdade fel` / `resolve_issues`) **tas det bort från den aktiva felloggen `logs/errors.log`**.
- **Kopieringen följer samma gräns (#F66)**: `📋 Kopiera dagens loggar` tar dagens `app.log`/`startup.log`-rader **plus hela `errors.log`** – alla kvarvarande, ej åtgärdade fel, oavsett när de först sågs. Åtgärdade fel följer aldrig med, eftersom de inte finns kvar i filen.

## 8. HÅRD REGEL – Skärmanpassning, HiDPI-skärpa, minnes-/energisnål drift, profil-underflik, ruta-val & sorterbara/flyttbara kolumner
- **Start i maxhöjd & anpassad bredd, minimera scroll**: utan tidigare sparad fönstergeometri startar fönstret i skärmens fulla tillgängliga höjd (`availableGeometry().height()`) med skärmanpassad bredd och kompakta marginaler.
- **Knivskarp HiDPI (`100 %–300 %`)**: `PassThrough`-skalning utan mellanskalningsoskärpa, skarp typsnitts-hinting, vektorikoner i fysiska enhetspixlar (`1.0x–3.0x` DPR i `ui/vector_icons.py`) och omritning av logotyp vid byte mellan skärmar med olika DPI (`_refresh_dpi_assets`).
- **Skarp vektorlogotyp överallt + redigerbara tryckoriginal**: används konsekvent på fönster, taskbar, bricka och dialoger (`core/app_icon.py`); rena konturkonverterade lager i `icons/*.svg` och `tryck/*.svg` (`tryck/E-postofferten-farg.svg` i 100 % plana färger).
- **Egen underflik för profiler (endast i appar som använder profiler)**: eftersom E-postofferten använder avsändarprofiler är *Inställningar → Avsändarprofiler* en egen dedikerad underflik med fast knapprad längst ned.
- **Val av ruta (`::ruta::` – 13 glastyper)**: finns både i sändflödets Steg 1 och i Mall-wizarden (`ui/template_wizard.py` Steg 2 & Steg 4).
- **Sortera och flytta kolumner**: alla flerkolumnstabeller och trädvyer (*Skicka-historik*, *Kontakter/Adressbok*, kontaktväljare) har klickbar kolumnsortering (`setSortingEnabled` / `sectionClicked`) och flyttbara kolumner med dra-och-släpp (`setSectionsMovable(True)`).
- **Minnes- och energisnål drift**: grova bakgrundstimers (`VeryCoarseTimer`), nedsaktad bakgrundspollning när fönstret är dolt/minimerat (`ui/idle_polling.py`) och begränsade LRU-ikoncachar med automatisk bakgrundstrimning.
- **Upphovsrätt & donation**: copyright finns i `LICENSE`, i `core/version.py` (`AUTHOR`/`COPYRIGHT`) och i donationsdialogen. **Den publika release-sidan och `README.md` ska vara fria från personuppgifter** – inget personnamn, ingen e-postadress, inget Swish-nummer och ingen PayPal-profill. Låsta donationsmottagare i `core/donate.py` får aldrig ändras.

## 9. HÅRD REGEL – ALDRIG merga eller skapa Pull Request (`PR`)
- Kör **aldrig** `git merge`, `gh pr merge`, squash/rebase-merge eller `gh pr create`. Arbetet sker direkt på den aktiva branchen och publiceras via release-synken (`tools/sync_latest_release.py`) – **inga PR:er, ingen merge**.

## 10. HÅRD REGEL – EN standardbranch som gäller även efter chattbyte
- Repot ska ha **endast en aktiv/standardbranch** (`arena/447b9635-mailoffer`). Vid ny chatt eller ny session ska arbetet **återupptas på exakt denna branch** – aldrig skapa en ny sidobranch per chatt och aldrig arbeta mot `main`.
- Om `main` finns kvar som skyddad standardbranch i GitHub-inställningarna (Arena-token saknar admin-scope) får den **aldrig användas för kod, uppdateringar eller release**; all release- och uppdateringslogik pekar på den aktiva branchen.

## 11. HÅRD REGEL – Autouppdatering kl. 00:00 varje dag om uppdatering finns
- Appen kör en daglig **00:00-autouppdatering**: första kontrollen efter midnatt (`should_midnight_auto_update` i `core/github_update.py`, sparat datum i `last_midnight_auto_update_date`) söker efter ny release och **installerar den automatiskt och tyst** – ingen nedladdningsdialog, inga modala varningsrutor.
- Vid lyckad installation: `cleanup_pre_update_backups` tar bort backupen, arbetsläget sparas i `update-session.json` och appen startar om tyst (minimerat). Misslyckas nattuppdateringen loggas felet **utan dialog** och appen fortsätter oförändrad.
- Kan stängas av i *Inställningar → 🔄 Uppdateringar* (`auto_midnight_update`, standard **på**); övriga tider gäller fortsatt 12-timmarsregeln som bara **anmäler** en uppdatering.

## 12. HÅRD REGEL – `::ruta::`-val endast i appar som hade det i `ttk`-versionen
- `::ruta::`-väljaren (13 glastyper) ska finnas i **alla appar som hade `::ruta::` i sin `ttk`-version** – E-postofferten hade det, så väljaren ska finnas både i sändflödets Steg 1 och i Mall-wizarden. Appar som aldrig haft `::ruta::` ska **inte** få väljaren påtvingad.

## 13. HÅRD REGEL – Automatisk omstart och start efter ALLA uppdateringar
- När en GitHub-uppdatering installerats klart (inga fel, minst en fil kopierad) ska appen **automatiskt starta om** – användaren ska aldrig behöva starta om manuellt. Inställningen `auto_restart_after_update` (standard **på**) styr detta i *Inställningar → 🔄 Uppdateringar*.
- Omstarten får **aldrig** stoppas av "stäng till brickan": `_restart_app()` sätter `_restarting_for_relaunch = True` och `closeEvent` släpper då igenom stängningen.
- Före omstarten sparas arbetsläget i `update-session.json` (utan lösenord) och återställs i den nya instansen; `main.pyw` väntar tills single-instance-låset är släppt innan ersättaren startas med `CREATE_NO_WINDOW`.
- Samma automatiska omstart gäller efter språkbyte, återställning av säkerhetskopia och manuellt vald uppdateringsinstallation.

## 14. HÅRD REGEL – Avancerat dagligt loggsystem: max 3 aktiva filer/dag + samlad aktiv fellogg
- Dagens aktiva loggar i `logs/` är **högst 3 filer**: `app.log`, `startup.log` och `errors.log` (`MAX_ACTIVE_LOG_FILES = 3` i `core/daily_logs.py`).
- `app.log` roterar vid 5 MB **till `logs/archive/YYYY-MM-DD/`** via `DailySizeRotatingHandler` – aldrig till `app.log.1`/`app.log.2`, så antalet aktiva filer aldrig ökar. Rester från gamla rotationer flyttas dit av `archive_stray_logs()`.
- Gårdagens loggar arkiveras verifierat (zip + innehållskontroll) och **raderas efter 7 dagar** (`RETENTION_DAYS = 7`, `prune_archived_logs`). Underhållet körs vid start, varje timme (`_log_maintenance_timer`) och via `run_daily_log_maintenance()`.
- **Aktiva loggar ligger direkt i `logs/`, aldrig i en undermapp** – undermappen `logs/archive/` är reserverad för arkiverat material (`YYYY-MM-DD/`). `stray_active_logs()`/`archive_stray_logs()` flyttar hem rester, så antalet aktiva filer aldrig blir fler än 3.
- `errors.log` är den **samlade felloggen med alla aktiva, ej åtgärdade fel** och arkiveras aldrig medan fel är öppna. När ett fel åtgärdats (automatiskt verifierat eller via `✅ Rensa åtgärdade fel`) tas det bort ur `errors.log` – se §7.

## 15. HÅRD REGEL – Mushjulet får ALDRIG ändra Glastyp (eller andra värdefält) & layouten ska kräva minimalt scrollande
- **Glastyp är förinställd på "Vindruta"** (`PLACEHOLDER_DROPDOWNS["ruta"][0]`) – när fältet byggs (`_rebuild_ph`), efter formulärrensning (`_reset_form_after_send`) och vid mallbyte. Standardvärdet sparas i `replacements_values` så att det gäller även nästa gång. Alla 13 glastyper finns kvar att välja bland.
- **Mallens platshållare måste stå KVAR när mallen laddas.** `_read_template()` läser mallen med `keep_unknown=True` (`parse_subject_and_body`), aldrig med `replacements={}` som standard – det raderade `::ruta::`/`::modell::`/`::reg::` redan vid mallvalet, så offerten visade "Glastyp: " tomt hur man än valde i rullgardinsmenyn. Bytet i menyn ska slå igenom i offerttexten direkt (`_on_ph_chg` → `_schedule_preview_refresh` → `apply_placeholders`).
- **Uppdateraren väljer zip via `BUILD_ID` (2026-11-24):** `_pick_download_asset` matchar releasens byggstämpel mot filnamnet. Tidigare togs den *första* zippen, så en kvarglömd äldre build kunde laddas ner. `tools/verify_release_assets.py` larmar om fler än ett zip-paket ligger uppe.
- **Tysta `except: pass` är förbjudna i `ui/` och `script/` (2026-11-24):** allt som fångas ska lämna ett spår (`log.debug(..., exc_info=True)`), annars är nästa felsökning blind. Undantag: `ui/wheel_guard.py` och `ui/idle_polling.py`, som körs i tighta loopar och har egna dokumenterade skäl. Bevakas av `tests/test_no_silent_exceptions.py`.
- **`logs/` är bara "tyst" när filen VÄXER (2026-11-24):** `is_noisy_change()` skiljer på ofarlig drift (loggen blir större, ny fil, lås/temp) och något som ska granskas (loggen krymper, försvinner eller ändras utan att växa). `is_noisy_path()` ensam var för trubbig.
- **`ui/editors.py` är borttagen (2026-11-24):** 956 rader som ingen importerade, med en dubblerad `SendConfirmDialog` som gjorde att redigeringar i fel klass inte fick någon effekt. Använd `ui/dialogs.py`.
- **Inga odefinierade namn (#2026-11-24):** `tests/test_no_undefined_names.py` går igenom alla källfiler och hittar namn som används men bara importeras i en *annan* funktion. `compileall` och enhetstesterna ser dem inte, och om anropet ligger i `try/except` syns ingenting alls i loggen. Verkligt fall: `get_logo_pixmap` i `_refresh_dpi_assets()` (gav `NameError` vid skärmbyte och lämnade logotypen i fel skala) och `Mapping` som saknades i `typing`-importen (fem funktioner). Importera på modulnivå när ett namn används på flera ställen.
- **Release-paketet laddas upp FÖRE det gamla raderas (2026-11-24):** `upload_release_assets()` laddar upp allt nytt först och städar sedan. Tidigare raderades det gamla zip-paketet innan det nya fanns uppe, och ett nätavbrott mitt i lämnade `Latest`-releasen helt utan paket – då kan appen inte uppdatera. Kör `python tools/verify_release_assets.py` efter varje publicering; den failar om zip eller manifest saknas. Akut reparation: kör workflowen **"Reparera release-paket"** (`.github/workflows/repair-release.yml`). Ladda aldrig upp release-tillgångar med `gh release upload --clobber` – den raderar innan den lägger till.
- **`changed_paths` får aldrig larma på appens egen loggning (2026-11-24):** `core/user_data_guard.is_noisy_path()` undantar `logs/`, `.data/pre_update_backups/` samt `*.log`, `*.lock`, `*.tmp`, `*.pid`. Utan det såg en växande `logs/errors.log` under uppdateringen ut som "uppdateringen rörde användardata" och **hela den korrekta installationen rullades tillbaka**. Riktig data (`.docx`, `.json`, `contacts.json`) ska fortfarande larma – det bevakas av `tests/test_update_failure_reported.py`.
- **Långa feltexter ska aldrig visas i en `QMessageBox` (2026-11-24):** den växer inte med innehållet, så tekniska rader klipps mitt i ett ord. Använd `ui/dialogs.UpdateFailureDialog`: kort begriplig sammanfattning först, hela texten bakom "Visa detaljer" i ett skrollbart och kopierbart fält.
- **Textskalan måste skalas i QSS:en, inte bara i `app.setFont()` (#F51, 2026-11-24):** `ui/styles.py` har hårdkodade `font-size: 10.5pt`. `scale_qss_fonts()` skalar alla sådana värden och `get_cached_qss()` har skalan i cache-nyckeln (annars serveras gamla storlekar). Nya hårdkodade `font-size` ska skrivas i pt så att de följer med. `text_scale` valideras i `core/settings_manager.py` till 85–150.
- **Inställningskort måste registreras i `_settings_search_groups` (#F52, 2026-11-24):** annars hittar sökfältet dem inte. Bygg kortet, lägg det i listan `(sökord, widget)`, därefter i `_wrap_scroll(...)`. Sökningen får bara röra `setVisible` – aldrig ta bort widgets.
- **Förslagslistor ska kontrolleras mot koden innan de skrivs (2026-11-24):** kör `python tools/check_suggestions_status.py` och föreslå bara det som står som *öppet*. Verktyget räknar ett förslag som BYGGT först när **alla** dess signaturer finns i källkoden, och det utesluter sin egen fil – annars hittar sökningen sina egna signatursträngar och allt ser byggt ut. Logga varje ny omgång i `docs/forslagslogg.md` med nya, aldrig återbrukade id (`#F51`–`#F60` = Omgång 12).
- **Skärmpassning gäller ALLA flikar och dialoger (2026-11-24):** `ui/screen_fit.install_screen_fit(app)` installeras i `main.pyw` och anpassar varje `QDialog`/`QMainWindow` som visas, samt vid skärm- och DPI-ändring. Regler: fönstret får **aldrig** vara större än skärmens tillgängliga yta; en dialog som är lägre än sitt innehåll får en **skrollbar yta** i stället för att klippas; en **knapprad** (Spara/Avbryt/OK) **pinnas utanför skrollen** så att de viktigaste knapparna alltid syns; en liten dialog töjs **inte** ut i onödan. Ingen `setMinimumSize` får kräva mer än 1024×600. Nya tester: `tests/test_screen_fit_wiring.py`.
- **Luftig layout gäller HELA appen (2026-11-24), inte bara steg 1:** adressbokens filterrad använder `WrapLayout` (radbryter i stället för att trycka ihop sökfält, kategori, språk och sortering), alla inmatningsfält är minst 32 px höga, etiketter får `minimumWidth == sizeHint` så att de aldrig klipps, kontaktlistan har minst 220 px höjd med 6 px radluft och kontaktredigeringsdialogen är minst 520 px bred med 12 px radavstånd. Nya tester: `tests/test_contacts_layout.py`.
- **Luftig layout (steg 1):** steg 1 använder `setContentsMargins(14, 12, 14, 12)`, `setSpacing(10)`, minst 32 px höga inmatningsfält, etiketter med `minimumWidth(150)` + `setWordWrap(True)`, rullgardinsmenyn minst 220×32 px och indikatorn en egen 34 px-kolumn. Inget fält får klippas eller tryckas ihop; hellre luft än att text försvinner.
- **Mushjul över formuläret får aldrig ändra värdet i `Glastyp`/`::ruta::` eller någon annan rullmeny – aldrig, inte ens efter ett klick och inte ens med listan öppen.** Valet görs med **klick i listan eller piltangenterna**; hjulet skickas alltid vidare till närmaste scrollbara yta (`_handle_wheel` + `_is_combo_control`, v3.1). Övriga värdefält (`QSpinBox`/`QDoubleSpinBox`, slider, dial) får bara byta värde via **klick** (inom 1,2 s – `_INPUT_GRACE_S`).
- **Fokus ger aldrig mushjulet rätt att ändra ett värdefält** (`_ensure_no_wheel_focus`): hjulet får aldrig flytta fokus, och fokus i ett värdefält är aldrig ett godkännande.
- **Item-vyer (`QListWidget`/`QTreeWidget`/`QTableWidget`/`QColumnView`) får inte sluka sidans scroll** – de skickar hjulet vidare när de inte själva kan scrolla (`_can_scroll_self`).
- **Minimalt scrollande i sändflödet**: stegraderna ①–④ är **en rad** med `setWordWrap(False)` + `Fixed` höjd, wizard-ytan har tighta marginaler (≤ 6 px uppe, ≤ 8 px spacing), och `_editor` samt mottagarlistan har **låg minimumhöjd + `QSizePolicy.Expanding`** så de växer med fönstret i stället för att tvinga fram scroll.
- **Dialoger ska alltid rymmas på skärmen** (`ui/screen_fit.py: fit_dialog_to_screen`): adressboken och andra fasta dialoger maximeras i höjd och anpassas i bredd till skärmen i stället för att öppnas utanför den.
- Reglerna verifieras av `tests/test_wheel_guard_ui.py` och `tests/test_layout_no_scroll.py`.

## 15. HÅRD REGEL – Minnesstryktålighet: stora filer får aldrig läsas in i RAM
- Release-zip **laddas alltid strömmande till disk** (`download_update_zip_to_disk`, 64 kB-chunkar, SHA-256 beräknas löpande). `download_update_zip` (som buffrar i minnet) används bara när en test-fetcher injicerats.
- Loggkedjan läser högst `MAX_READ = 256 kB` per källa och pass (`core/error_log.py`) och högst `MAX_ARCHIVE_READ_BYTES = 16 MB` per fil vid arkivering (`core/log_archive.py`). Större filer hoppas över och rapporteras i stället för att riskera `MemoryError`.
- `MemoryError` ska alltid fångas i logg-/arkivvägen, aldrig döda insamlingstråden, och aldrig ge ett tomt felmeddelande – visa undantagstypen eller en tydlig förklaring.
- Minnesanvändningen för en uppdateringskontroll ska vara konstant (~MB) oavsett release-storlek; verifierat med `tracemalloc` i test.

## 15b. HÅRD REGEL – Rådgivande SEND_CHECK-rader är ALDRIG fel i loggen
- **Rådgivande sändningskontroller** (`SEND_CHECK signature_not_configured`, `SEND_CHECK DNS incomplete…`, `SPF/DMARC receiver evaluation…`, `remote_images`, `unresolved_placeholder`, `empty_subject`) är **konfigurationsinformation**, inte driftfel. De loggas i `app.log` men får **aldrig** hamna i den aktiva felloggen `logs/errors.log` (`core/error_log.py: is_advisory`).
- Redan registrerade rådgivningsposter **arkiveras och tas bort automatiskt** av `purge_advisory_issues` (körs i samma pass som build-rensningen). Användaren ska aldrig behöva städa `errors.log` manuellt.
- En post som innehåller både en rådgivning **och** en riktig krasch (`Traceback`/`Error:`) räknas alltid som fel – rådgivningen får aldrig dölja ett verkligt problem.

## 16. HÅRD REGEL – Autosparat utkast får ALDRIG tjata
- Frågan "Ett autosparat utkast finns. Återställa det?" ställs **högst en gång per appkörning** (`_draft_prompt_shown`), bara när fönstret är synligt **och** aktivt, och aldrig medan `_send_busy` pågår. Flaggan `_draft_pending` nollställs alltid i `finally` – även vid fel.
- Ett utkast **sparas bara om det finns verkligt innehåll** (`_has_compose_content`: ämne, brödtext, fritext, mottagare eller bilagor). Tomt formulär skapar inget utkast och ett gammalt tomt/oläsbart utkast tas bort tyst vid start.
- Autosparning är tyst: inga dialoger, ingen statusrad när inget ändrats, och timern går var 10:e sekund i stället för var 2:a (energisnålare).
- **Tyst sparindikator (#F15)**: när ett utkast faktiskt sparats visas `💾 Utkast sparat HH:MM` i en **egen** statuswidget (`_sb_draft`) som släcks av sig själv efter 6 s. Den får aldrig skriva över huvudstatusen (`_sb_label`, t.ex. "Skickar…") och aldrig visas som dialog.
- Ett väntande utkast får **aldrig blockera sändning** – `_begin_send` nollställer flaggan i stället för att avbryta med "Återställ eller kasta…".

## 18. HÅRD REGEL – Release-grindar, release-manifest & självläkning (v5.7)
- **Ingen release utan grön grind**: `core/release_verify.py: verify_release_ready()` körs av `tools/sync_latest_release.py` INNAN taggen flyttas. Den kontrollerar att all Python kompilerar, att `BUILD_ID` matchar noten, att inga binärer/hemligheter/användardata följer med, att kritiska startfiler finns och att inga kärnmoduler importerar saknade moduler. `ok=False` → publicera aldrig.
- **Release-manifest (`RELEASE-MANIFEST.json`)** byggs av `core/release_manifest.py` och bifogas releasen tillsammans med `<app>-<build>.zip`. Det innehåller SHA-256 + storlek för **varje** fil. `extract_update_zip()` verifierar manifestet innan något skrivs in i installationen – en halv eller manipulerad nedladdning stoppas, och filer utanför manifestet tas bort.
- **Enda sanningen för paketinnehåll**: `collect_release_files()` / `is_release_member()` används av både release-verktyget och uppdateraren. Användardata (`Mallar/`, `adresslistor/`, `logs/`, `.data/`, `*.json`) följer **aldrig** med; binärer (`.exe`, `.dll`, `.pem`, `.key` …) och hemlighetsnamn (`secret`, `credential`, `id_rsa`, `.netrc`) stoppar hela releasen.
- **Release-noten hålls kort och fri från personuppgifter**: `tools/build_release_notes.py: render_clean_notes()` genererar noten från repot (`--note`, commit-textens `Not:`-rad eller ämnet, README:s funktioner/kom igång, högst 5 tidigare bygg, licens). Noten får vara **högst ~4 000 tecken**, innehålla exakt en `<!-- build: … -->`-markör och **aldrig** personnamn, e-postadresser, Swish-nummer eller PayPal/Ko-fi-länkar. Upprepad körning ger identisk text (idempotent).
- **Release-sidan håller ett aktuellt paket**: zip + `RELEASE-MANIFEST.json` (manifestet laddas upp sist); äldre `*.zip` på release-sidan tas bort automatiskt.
- **Testbrus är aldrig driftfel**: fel som kastas med flit av testsviten (t.ex. simulerad "filen är låst" med en `tests/…`-sökväg i tracebacken) loggas aldrig i `logs/errors.log` (`core/error_log.py: is_test_fixture`).
- **Kort README**: `README.md` ska vara en kort översikt (cirka 100 rader) – funktioner i punktform, kom igång, uppdatering, tester, struktur. Ingen lång historik och inga personuppgifter.
- **Ingen e-postadress får publiceras**: `find_email_leaks()` i `core/release_manifest.py` stoppar release-grinden om en riktig adress finns i repot. Dokumentationsadresser (`example.com`, `example.se`, `*.test`, `*.invalid`) är tillåtna. Adresslistor (`adresslistor/contacts.json`), `Mallar/`, `.data/` och `logs/` får **aldrig** ingå i git eller i ett release-paket.
- **Användardata skrivs aldrig över vid uppdatering**: `core/user_data_guard.py` är enda sanningen. `apply_update_from_dir()` tar en bild av användardatan före kopieringen, verifierar efteråt och **återställer filerna + backar hela uppdateringen** om något ändrats. `extract_update_zip()` tar bort användardata som smugits in i paketet. Gäller även inställningar i `%APPDATA%\E-postofferten`, `~/Library/Application Support/E-postofferten` och `~/.config/E-postofferten`.
- **Självläkning vid start**: `core/self_heal.py: self_check()` återskapar `logs/`, `.data/` och `Mallar/`, lagar en trasig `email_settings.json` (den gamla filen flyttas till `*.broken-<tid>`, raderas aldrig), skapar `app.log`/`errors.log`, städar halva nedladdningar och cachar äldre än 7 dagar (max 512 MB). Tyst, idempotent och kastar aldrig vidare fel – appen ska alltid starta.

## 19. HÅRD REGEL – PIN-skydd för adressboken och lokal PDF-export (F42/F43)
- **Adressboken kan PIN-skyddas av administratören** (`core/addressbook_pin.py`, `ui/addressbook_lock.py`). Koden krävs för att **lägga till och ta bort** adresser (`ContactStore.add/delete/upsert`, import, wizard). Att läsa, filtrera, exportera eller använda adresserna som mottagare ska **aldrig** kräva PIN.
- PIN-koden får **aldrig sparas i klartext** (PBKDF2-HMAC-SHA256, 200 000 iterationer, salt per installation, konstant-tidsjämförelse) och får **aldrig** loggas. `LOCKOUT_AFTER = 5` felaktiga försök ger `LOCKOUT_SECONDS = 30` väntetid.
- Glömd kod återställs bara genom att filen `.data/addressbook_pin.json` tas bort – ingen bakdörr får byggas in.
- **PDF-export av kontakter** (`core/contact_pdf.py`) sker helt lokalt via Qt (`QPdfWriter`): inga nya beroenden, ingen nättjänst, och kontakterna får aldrig ändras av exporten. Saknas Qt ska ett tydligt fel visas i stället för en krasch.

## 19b. HÅRD REGEL – Fyra saker som alltid ska vara sanna om användardata
De här fyra modulerna finns för att skydda data som användaren inte kan återskapa. Ordningen och gränserna får inte luckras upp:

- **Ångra borttagning** (`core/undo_slot.py`): `UndoSlot` håller det senast borttagna objektet i `DEFAULT_WINDOW_SECONDS = 30` sekunder. Bara det **senaste** kan ångras, och fönstret får aldrig förlängas av nya borttagningar. Tidslogiken tar en `clock`-parameter så att den kan testas utan att sova. `ContactStore` får bara komma ihåg borttagningen **efter** att filen skrivits – annars pekar "Ångra" på något som aldrig togs bort.
- **Inställningsflytt** (`core/settings_transfer.py`): exporten innehåller **aldrig** lösenord, PIN-hashar eller kontaktdata, och importen filtrerar bort dem en gång till (en manipulerad fil ska inte kunna smuggla in ett lösenord). Importen säkerhetskopierar `email_settings.json` till `*-innan-import-<tid>.json` innan något skrivs. Adressboken rörs aldrig.
- **Kontaktens anteckning** (`Contact.note`, #F57): sparas bara när den är ifylld, och en uppdatering utan anteckning **behåller** den befintliga. Anteckningen följer med i CSV-exporten och i `merge_contact_rows`.
- **Kontaktens historik** (`core/contact_history.py`, #F58) och **ämnesförslagen** (`core/subject_suggestions.py`, #F60) är **läsning** av `sent_history.json` – de får aldrig skriva i historiken, och trasiga rader ska hoppas över i stället för att krascha dialogen.

## 19c. HÅRD REGEL – Omstarten och autostarten ska bevisa sig, inte antas fungera (#F62)
Två saker som alltid måste vara sanna, för att en uppdatering som "ser klar ut" inte ska lämna användaren med gammal kod i minnet eller utan program:

- **Omstart efter uppdatering kvitteras.** `ui/main_window.py: _restart_app()` skriver `.data/relaunch-pending.json` med den build som ligger **på disk** (`core/relaunch.installed_build_id()`), startar övervakaren och begär omstart. Nästa instans läser kvittot i `main.pyw` och loggar `RELAUNCH OK` eller `RELAUNCH FEL` – en omstart till gamla filer är ett **fel som ska synas i loggen**, aldrig något som förklaras bort. `.data/instance-heartbeat.json` skrivs av varje riktig instans och är det enda beviset på att appen är tillbaka.
- **Startkedjan har reservvägar.** `core/relaunch.spawn_replacement()` provar, i ordning: `wscript.exe` med full System32-sökväg + `//B //nologo`, `wscript.exe` via PATH, `pythonw main.pyw` och sist `sys.executable main.pyw`. Först när alla fallerar ger appen upp – och då skrivs `RELAUNCH MISSLYCKADES` till `logs/startup.log` och användaren får en MessageBox. `EmailApp_RELAUNCH`-flödet får aldrig avslutas med ett tyst `except`.
- **Övervakaren är sista reserven.** `tools/relaunch_watch.py` startas av både UI:t (före avslut) och `main.pyw` (i `finally`), men bara **en** gång per omstart (spärr i `.data/relaunch-watchdog.json` som pekar på övervakarens PID). Den väntar på att den gamla processen dör, ger ersättaren `--grace` sekunder att pulsa och startar sedan appen själv. Den får aldrig starta en dubbel instans när hjärtpulsen redan finns.
- **Autostarten kan testas på riktigt.** `core/autostart_probe.py` kör **exakt** det registrerade kommandot med `--autostart-probe`; den instansen skriver `.data/autostart-probe.json` och avslutar utan fönster. Knappen "Testa autostart nu…" i Inställningar kräver kvittot – ett tomt svar är ett ärligt nej, inte en gissning. Sonderingen får aldrig öppna ett extra programfönster eller röra inställningarna.
- **Klassificeringen får aldrig kasta.** `SettingsManager.classify_autostart()`/`get_autostart_info()` returnerar `stale_path` respektive `command_error` när t.ex. `Starta EmailApp.vbs` saknas – ett undantag där skulle stoppa hela startkontrollen. OS-blockering (StartupApproved) rapporteras men kringgås **aldrig**.
- **En beställd omstart får inte vänta för evigt.** `_finish_update_restart()` väntar högst `UPDATE_RESTART_MAX_WAIT_S = 120` sekunder på pågående sändning/dialog, och ett misslyckat sessionsparande stoppar **inte** omstarten – arbetsläget är en bekvämlighet, uppdateringen är ett krav.
- **Autostarten verifieras och lagas vid varje start (#F66).** `core.desktop_startup.ensure_autostart(settings)` läser läget via `get_autostart_info()`, registrerar om posten när den saknas eller pekar fel och verifierar därefter. Statusarna är `off` (avstängd av användaren – rörs aldrig), `ok`, `repaired`, `blocked` (Windows tillåter inte – rapporteras, kringgås **aldrig**) och `failed`. Funktionen kastar aldrig, och `main.pyw` loggar `Autostart: status=… ok=… klass=… blocked=… command=…`.
- **Startkedjan syns i loggen (#F66).** `core.relaunch.launch_chain_report()` kräver att `main.pyw` finns på disken (annars `ok=False`, även om kommandona går att bygga), och `log_launch_chain()` skriver `STARTKEDJA (start|omstart): startvägar=… vbs=… skript=… pythonw=… övervakare=…` till `logs/startup.log` vid start och före varje omstart – från både `main.pyw` och `_restart_app()`. En trasig uppdatering ska synas i loggen *innan* datorn startas om.

## 19d. HÅRD REGEL – Luften ska komma från en skala, inte från lösa siffror (#F63)
Gränssnittet ska andas, men aldrig på bekostnad av att allt syns utan scroll. Därför:

- **En källa för avstånd.** All luft (sidmarginaler, sektionsavstånd, radavstånd, kontrollmått) hämtas från `ui/spacing.py`: `metrics()`, `page_margins()`, `group_margins()` och `control_paddings()`. Nya `setContentsMargins`/`setSpacing`-värden i `ui/main_window.py` eller QSS-mått i `ui/styles.py` ska läggas i skalan i stället för att skrivas som magiska tal.
- **Nivån väljs, den gissas inte.** `air_level(width, height, text_scale, enabled=)` ger `compact` när fönstret är litet (<960×640) eller textskalan är ≥125 %, `airy` bara vid stor skärm (≥1280×820) med normal text, annars `normal`. `ui/main_window.py: _apply_air_spacing()` är den **enda** platsen som sätter luften; `resizeEvent` byter bara nivå när tröskeln faktiskt korsas.
- **Skickaflödet är undantaget.** `_build_send_wizard_tab` behåller kompakta marginaler (`≤6` överkant, `setSpacing(≤8)`) och `_apply_air_spacing` får **aldrig** röra den fliken. `tests/test_layout_no_scroll.py` och `tests/test_airy_layout.py` vaktar detta – luften får inte återinföra scrollande.
- **Avstängningen fungerar direkt.** Inställningen `airy_layout` (default `True`) slår av hela skalan utan omstart; avstängt läge ger alltid `compact`. `metrics()` returnerar en **kopia**, så en anropare kan inte förstöra skalan för nästa.

## 19e. HÅRD REGEL – Massutskicket ska hålla sig inom webhotellets gräns (#F64)
Ett stort utskick får aldrig spränga kontots kvot, och får aldrig tappas bort mellan två etapper:

- **Gränsen bor i avsändarprofilen.** `hourly_limit`, `daily_limit` och `batch_delay_minutes` (i `core/sender_profiles.py`) är kontots gräns, inte appens. `0` = ingen gräns och då skickas allt på en gång precis som förut.
- **Planeringen är ren logik.** `core/mail_quota.plan_batches(total, limits, times, now)` delar upp mottagarna; fönstren är glidande (60 min / 24 h) och `delay_minutes` är ett **minimum** mellan etapper – kortare väntetid får aldrig användas för att "skynda på". 420 mottagare med 300/timme blir alltid 300 nu och 120 efter en timme.
- **Kön tål en omstart.** `.data/mass-mail-queue.json` (`core/mass_mail_queue.py`) håller kvar mottagare, sändningstider och status; filen skrivs atomiskt och en trasig fil ignoreras i stället för att krascha. Den får **aldrig** innehålla lösenord – profilen läses färsk vid varje etapp.
- **Ett fel pausar, det fortsätter aldrig tyst.** Misslyckas en etapp markeras mottagarna som misslyckade, kön sätts i paus och användaren får besked; inget skickas vidare förrän "Fortsätt kön" tryckts.
- **Etappens resultat är inte hela utskicket.** `_handle_send_done`/`_handle_send_err` måste känna igen `_mass_sending` och bokföra i kön – annars töms formuläret och appen påstår att allt är skickat efter första etappen.
- **Brev utan platshållare är en förstklassig mall.** En mall med bara `ÄMNE:` och brödtext ska gå att skicka till hundratals mottagare: inga fält att fylla i, ämnet lämnas orört (ingen modell/reg läggs till när värdena saknas), och signatur + avsändare kommer från profilen. Exempel: `Mallar/Exempel – Informationsbrev utan fält.txt`, vaktat av `tests/test_mass_mail_flow.py`.

## 19f. HÅRD REGEL – Adressboken ska använda skärmen, inte gömma sig (#F65)
Adressboken är den dialog användaren arbetar i längst – den får aldrig kännas trång:

- **Luften kommer från skalan.** `AddressBookDialog._air()` läser `ui/spacing.metrics()` (page/section/row/label_gap). Inga nya magiska marginaler i dialogen.
- **Tre paneler, ingen tom yta.** Kategorier | kontakter | detaljpanel (`_build_details_pane`). Detaljpanelen visar markerad kontakt (namn, e-post, företag, kategori) och knapparna Lägg till i To / Redigera / Ta bort. Splittern har stretch 1 på kontaktlistan och `setSizes([240, 640, 340])`.
- **Helskärm.** `showEvent` kallar `fit_dialog_to_screen(self, fraction=0.96, min_width=1000, min_height=680)`, fönstret kan maximeras/minimeras och har storlekshandtag. `setMinimumSize(520, 400)` **måste** stå kvar – `tests/test_screen_fit_wiring.py` kräver att ingen dialog kräver mer än 1024×600.

## 19g. HÅRD REGEL – Mall och avsändarprofil ska höra ihop (#F65)
Fel brev från fel bolag är det dyraste misstaget appen kan göra. Därför:

- **En regel, en motor.** `template_profile_rules` = `{mallnamn: [profil-id]}`. Saknad mall = alla får, tom lista = ingen får. All kontroll går genom `core.send_safety.template_allowed`; `core.template_bindings` får bara bygga och läsa reglerna, aldrig tolka dem själv.
- **Reglerna får inte muteras.** `set_profile_access`/`set_profile_templates`/`allow_everything` returnerar **nya** regler; anroparen ansvarar för att spara och rulla tillbaka vid misslyckat `settings.save()`.
- **Aldrig öppna en spärr av misstag.** Att släppa en profil fri får bara ta bort *den* profilen ur reglerna, och en regel som tillåter alla profiler städas bort (den är ingen begränsning).
- **Synligt överallt.** Profilkortet visar `🔗 N av M mallar`, steg ① visar `🔗 Mallen hör till: …`, steg ④ visar en röd varning när mallen inte hör till profilen, mallistan filtreras per profil, och förhandskontrollen lägger blockeraren `profile_template`. Ingen av dessa får tas bort – de är fyra lager av samma skydd.

## 19h. HÅRD REGEL – Layout och widget är inte samma sak (#F66)
`QWidget.isAncestorOf()` tar bara emot `QWidget`. Layouter (`QFormLayout`, `QVBoxLayout`, …) är **inte** widgetar, och `findChildren(QFormLayout)` returnerar just layouter.

- **Fråga alltid den ägande widgeten.** `ui/main_window.py: _in_send_flow()` gör `target = widget.parentWidget()` när argumentet inte är en `QWidget`, kontrollerar `isinstance(target, QWidget)` och anropar först därefter `send_tab.isAncestorOf(target)`. En layout utan ägare (eller utan `parentWidget`) räknas som "inte i skickaflödet".
- **Ett förväntat läge ska inte ge spårning i felloggen.** Bara `RuntimeError` (Qt-objektet borttaget under ombyggnad) fångas, och det loggas med `log.debug(...)` **utan** `exc_info=True` – annars blir varje storleksändring ett "öppet fel".
- **Undantaget fick aldrig tysta hela beräkningen.** Felet avbröt `_apply_air_spacing()` innan luften sattes, så formulärraderna blev aldrig luftiga. `tests/test_send_flow_layout_guard.py` kör den riktiga metoden mot falska Qt-objekt och vaktar både layout-argumentet och att inget undantag läcker ut.

## 19i. HÅRD REGEL – Ett hängande test ska fällas, inte väntas på (#F66)
Windows-jobbet stod i **sex timmar** och avbröts av GitHub utan att peka ut vilket test som hängde (bygg 2026102411 och tidigare). En grön/långsam körning utan besked är värre än ett tydligt fel.

- **Tidsgräns per testfil.** `tools/run_windows_tests.py` kör barnet med `timeout=WINDOWS_TEST_TIMEOUT_S` (standard 900 s) och avslutar med kod `3` vid överskridande.
- **Beskedet ska gå att handla på.** Vid timeout skrivs `::error title=TIMEOUT <fil> (<sekunder> s)::Testet hängde …` med den sista utskriften. Barnet schemalägger `faulthandler.dump_traceback_later(WINDOWS_STACK_DUMP_S)` (standard 600 s), så alla trådars stackar finns i loggen.
- **Jobbet får inte blockera kön.** `.github/workflows/tests.yml` har `timeout-minutes: 45` på Windows-jobbet. Höj aldrig gränsen utan att först förklara vilket test som behöver tiden.
- **Testet ska namnges, inte gissas.** Varje test skriver `[TEST] <id>` före sig (obuffrat, `PYTHONUNBUFFERED=1` i barnets miljö) och föräldern rapporterar den sista markören i timeout-annoteringen. Första körningen med skyddet pekade ut `test_wizard_ui.py` – innan dess var hängningen namnlös i sex timmar.
- **Ingen modal i ett dolt fönster.** `_show_update_failure()` får bara använda `dialog.exec()` när fönstret är synligt och inte minimerat; annars visas felet icke-modalt (`setModal(False)`, `WA_DeleteOnClose`) med besked i statusraden. En modal ruta som ingen kan stänga stoppar den automatiska omstarten – samma krav som §13. `test_partial_update_does_not_restart` patchade tidigare bara `QMessageBox`, öppnade den riktiga modalen och hängde Windows-sviten i 15 minuter.
- **Testerna vaktar sig själva.** `tests/test_windows_runner_hang_guard.py` kräver tidsgräns, stack-dump, `[TEST]`-markör, timeout-annotering, ett jobbtak på högst 60 minuter och att det kända hänget är lagat.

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
- **Dagens loggtext ska gå att kopiera med ett klick** (`core/log_copy.py`,
  `#F61`). Knappen **📋 Kopiera dagens loggar** i Loggar-fliken lägger
  `app.log`, `startup.log` och `errors.log` – samt rader som redan roterats
  till `logs/archive/<dagens datum>/` – i urklipp som **en** text med rubriker,
  filstorlek, version och bygg-id. Urvalet är **endast dagens rader**: äldre
  dygn filtreras bort, även ur `errors.log`, och där avgör `last=`-datumet om
  en post får följa med (ett fel som fortfarande inträffar idag hör hit, ett
  som inte setts sedan i förrgår gör det inte). Äldre arkivdagar ingår aldrig.
  Reglerna:
  `flush_logging()` **före** läsning (annars saknas de sista raderna), högst
  `MAX_FILE_BYTES = 2 MiB` per fil (bara filens slut), saknade eller oläsbara
  filer hoppas över i stället för att kasta, och knappen får **aldrig** lämna
  en tom statusrad. **🔒 Kopiera utan adresser** maskerar e-postadresser
  (`***@domän`) – ingenting mer, och texten säger det rakt ut. `Ctrl+Shift+C`
  gäller bara på Loggar-fliken (`WidgetWithChildrenShortcut`), aldrig globalt.
- **Byggstämpeln är sanningen om vad som körs.** Rapporterar appen en
  äldre `BUILD_ID` efter en installation är det ett fel som ska undersökas
  – aldrig förklaras bort med "samma version".

## 17. HÅRD REGEL – Förslagslistor skrivs ALLTID ut i chatten (10 nya var 10:e meddelande + 25 unika konkurrentförslag)
- Efter **var 10:e chattmeddelande** ska en ny lista på **10 helt nya förbättringsförslag** (aldrig återbrukade från tidigare omgångar i `docs/forslagslogg.md`, `docs/25-produktforslag.md` eller `docs/VAD-SAKNAS.md`) **alltid skrivas ut direkt i chatten** och loggas i `docs/forslagslogg.md`.
- Likaså ska begärda 25-listor med nya funktioner som konkurrenter saknar och användare efterfrågar **alltid skrivas ut i chatten** och bokföras så att de aldrig återbrukas senare.
