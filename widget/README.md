# Windows-Widget

Kleines Desktop-Fenster mit fünf Seiten: Live, Strompreis, Akku, Heute und Ersparnis.

## Bauen

1. Aus dem NuGet-Paket `Microsoft.Web.WebView2` diese drei Dateien in diesen Ordner legen: `Microsoft.Web.WebView2.Core.dll`, `Microsoft.Web.WebView2.WinForms.dll` und `WebView2Loader.dll` (x64).
2. `adresse.txt` mit der Adresse der Solix-Seite anlegen, zum Beispiel `http://DEINE-ADRESSE:5000`.
3. `build.cmd` starten, danach `SolixWidget.exe` öffnen.

## Einstellungen

Der Menüknopf oben rechts, ein Rechtsklick auf das Widget oder „Einstellungen“ am Symbol neben der Uhr öffnen die Einstellungsseite im Fenster: Größe, Darstellung (Windows, Hell, Dunkel), Vordergrund und Start mit Windows. Jede Änderung gilt sofort. „Zurück“ oder Escape schließt die Seite.

Ohne eigene Position steht das Widget unten rechts auf dem Hauptbildschirm. „Zurücksetzen“ in den Einstellungen oder „Standardposition“ im Menü des Symbols neben der Uhr setzt es dorthin zurück.

Programm, DLLs, Adresse und Einstellungen stehen in `.gitignore` und bleiben auf dem Rechner.
