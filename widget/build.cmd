@echo off
rem Baut SolixWidget.exe mit dem in Windows enthaltenen C#-Compiler
cd /d "%~dp0"
C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe /nologo /codepage:65001 /target:winexe /platform:x64 /optimize+ /out:SolixWidget.exe /resource:ansicht.js,ansicht.js /resource:seiten.js,seiten.js /resource:einstellungen.js,einstellungen.js /r:System.dll,System.Drawing.dll,System.Windows.Forms.dll,Microsoft.Web.WebView2.Core.dll,Microsoft.Web.WebView2.WinForms.dll SolixWidget.cs
