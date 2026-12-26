# Windows-Widget

Kleines Desktop-Fenster mit fünf Seiten: Live, Strompreis, Akku, Heute und Ersparnis.

## Bauen

1. Aus dem NuGet-Paket `Microsoft.Web.WebView2` diese drei Dateien in diesen Ordner legen: `Microsoft.Web.WebView2.Core.dll`, `Microsoft.Web.WebView2.WinForms.dll` und `WebView2Loader.dll` (x64).
2. `adresse.txt` mit der Adresse der Solix-Seite anlegen, zum Beispiel `http://DEINE-ADRESSE:5000`.
3. `build.cmd` starten, danach `SolixWidget.exe` öffnen.

Programm, DLLs, Adresse und Einstellungen stehen in `.gitignore` und bleiben auf dem Rechner.
