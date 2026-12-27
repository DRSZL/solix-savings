// Solix-Widget: kleines rahmenloses Fenster, das die Dashboard-Seite kompakt anzeigt (WebView2).
// Bauen: build.cmd (nimmt die drei js-Dateien mit in die EXE auf). Die Adresse der Seite steht in adresse.txt neben der EXE.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;
using System.Windows.Forms;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;
using Microsoft.Win32;

static class Program {
  [DllImport("user32.dll")] static extern bool SetProcessDPIAware();
  [STAThread] static void Main() {
    bool first; using (var m = new Mutex(true, "SolixSavingsWidget", out first)) {
      var wake = new EventWaitHandle(false, EventResetMode.AutoReset, "SolixSavingsWidgetZeigen");
      if (!first) { wake.Set(); return; } // läuft schon: vorhandenes Fenster wieder zeigen
      SetProcessDPIAware(); Application.EnableVisualStyles();
      try { var w = new Widget(); new Thread(delegate() { while (true) { wake.WaitOne(); try { w.BeginInvoke((Action)w.Reveal); } catch { } } }) { IsBackground = true }.Start(); Application.Run(w); }
      catch (Exception e) { MessageBox.Show(e.Message, "Solix-Widget", MessageBoxButtons.OK, MessageBoxIcon.Error); }
    }
  }
}

class Widget : Form {
  [DllImport("user32.dll")] static extern bool ReleaseCapture();
  [DllImport("user32.dll")] static extern IntPtr SendMessage(IntPtr h, int msg, IntPtr w, IntPtr l);
  [DllImport("dwmapi.dll")] static extern int DwmSetWindowAttribute(IntPtr h, int attr, ref int v, int size);
  const string RunKey = @"Software\Microsoft\Windows\CurrentVersion\Run", RunName = "SolixWidget";
  const int BaseW = 312, BaseH = 340; // Breite und Stufen wie im Frame-TV-Widget
  static readonly string[] Sizes = { "0.88", "1", "1.2" };
  readonly string dir = AppDomain.CurrentDomain.BaseDirectory;
  readonly Dictionary<string, string> cfg = new Dictionary<string, string>();
  readonly WebView2 web = new WebView2();
  readonly NotifyIcon tray = new NotifyIcon();
  readonly System.Windows.Forms.Timer retry = new System.Windows.Forms.Timer();
  readonly ContextMenuStrip menu = new ContextMenuStrip();
  readonly Uri home; readonly float dpi; double zoom = 1; bool loaded, openSettings;

  public Widget() {
    var f = Path.Combine(dir, "adresse.txt");
    if (!File.Exists(f)) throw new Exception("In adresse.txt neben dem Programm fehlt die Adresse der Dashboard-Seite.");
    home = new Uri(File.ReadAllText(f).Trim());
    if (home.Scheme != "http" && home.Scheme != "https") throw new Exception("Die Adresse in adresse.txt muss mit http:// oder https:// beginnen.");
    if (File.Exists(CfgFile)) foreach (var l in File.ReadAllLines(CfgFile)) { var i = l.IndexOf('='); if (i > 0) cfg[l.Substring(0, i)] = l.Substring(i + 1); }
    using (var g = Graphics.FromHwnd(IntPtr.Zero)) dpi = g.DpiX / 96f;
    Text = "Solix-Widget"; FormBorderStyle = FormBorderStyle.None; ShowInTaskbar = false; StartPosition = FormStartPosition.Manual; AutoScaleMode = AutoScaleMode.None;
    BackColor = Color.FromArgb(22, 38, 44); TopMost = Get("vordergrund", "1") == "1"; Icon = MakeIcon();
    if (Array.IndexOf(Sizes, Get("groesse", "1")) < 0) cfg["groesse"] = "1";
    SetSize(Get("groesse", "1")); Place();
    web.Dock = DockStyle.Fill; web.DefaultBackgroundColor = BackColor; Controls.Add(web);
    tray.Icon = Icon; tray.Text = "Solix-Widget"; tray.Visible = true; tray.ContextMenuStrip = menu;
    tray.MouseClick += delegate(object s, MouseEventArgs e) { if (e.Button == MouseButtons.Left) Toggle(); };
    menu.Opening += delegate { FillMenu(); }; FillMenu();
    retry.Interval = 30000; retry.Tick += delegate { retry.Stop(); web.CoreWebView2.Navigate(home.ToString()); };
    Load += delegate { Init(); };
    UserPreferenceChangedEventHandler look = delegate { try { BeginInvoke((Action)Tell); } catch { } }; SystemEvents.UserPreferenceChanged += look; // Windows hell oder dunkel
    EventHandler moved = delegate { try { BeginInvoke((Action)Place); } catch { } }; SystemEvents.DisplaySettingsChanged += moved; // anderer Bildschirm oder andere Auflösung
    FormClosed += delegate { SystemEvents.UserPreferenceChanged -= look; SystemEvents.DisplaySettingsChanged -= moved; };
    FormClosing += delegate { SavePos(); tray.Visible = false; };
  }
  protected override CreateParams CreateParams { get { var c = base.CreateParams; c.ExStyle |= 0x80; return c; } } // nicht in Alt+Tab
  protected override void OnHandleCreated(EventArgs e) { base.OnHandleCreated(e); int v = 2; try { DwmSetWindowAttribute(Handle, 33, ref v, 4); } catch { } } // runde Ecken

  async void Init() {
    try {
      var data = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "SolixWidget");
      await web.EnsureCoreWebView2Async(await CoreWebView2Environment.CreateAsync(null, data, null));
      var c = web.CoreWebView2; c.Settings.AreDevToolsEnabled = false; c.Settings.AreDefaultContextMenusEnabled = false; c.Settings.IsStatusBarEnabled = false; c.Settings.IsZoomControlEnabled = false; c.Settings.AreBrowserAcceleratorKeysEnabled = false;
      foreach (var js in new[] { "ansicht.js", "seiten.js", "einstellungen.js" }) using (var r = new StreamReader(typeof(Widget).Assembly.GetManifestResourceStream(js), Encoding.UTF8)) await c.AddScriptToExecuteOnDocumentCreatedAsync(r.ReadToEnd());
      c.WebMessageReceived += delegate(object s, CoreWebView2WebMessageReceivedEventArgs e) { string m = null; try { m = e.TryGetWebMessageAsString(); } catch { } OnMessage(m); };
      c.NavigationStarting += delegate(object s, CoreWebView2NavigationStartingEventArgs e) { Uri u; if (Uri.TryCreate(e.Uri, UriKind.Absolute, out u) && u.Scheme != "data" && u.Authority != home.Authority) e.Cancel = true; };
      c.NewWindowRequested += delegate(object s, CoreWebView2NewWindowRequestedEventArgs e) { e.Handled = true; };
      c.NavigationCompleted += delegate(object s, CoreWebView2NavigationCompletedEventArgs e) {
        if (e.IsSuccess) return;
        loaded = false; c.NavigateToString("<body style='margin:0;height:100vh;display:grid;place-items:center;background:#16262c;color:#fff;font:15px Segoe UI;text-align:center'><div>Die Solix-Seite ist gerade nicht erreichbar.<br>Neuer Versuch in 30 Sekunden.</div>"); retry.Start(); };
      web.ZoomFactor = zoom; c.Navigate(home.ToString());
    } catch (Exception e) { MessageBox.Show("Die Anzeige konnte nicht starten: " + e.Message, "Solix-Widget"); Close(); }
  }
  void OnMessage(string m) {
    if (m == "drag") { ReleaseCapture(); SendMessage(Handle, 0xA1, (IntPtr)2, IntPtr.Zero); SavePos(); Tell(); }
    else if (m == "ready") { loaded = true; Tell(); if (openSettings) { openSettings = false; web.CoreWebView2.PostWebMessageAsString("einst"); } }
    else if (m == "vordergrund") { TopMost = !TopMost; Set("vordergrund", TopMost ? "1" : "0"); Tell(); }
    else if (m == "autostart") { try { AutoStart = !AutoStart; } catch { } Tell(); }
    else if (m == "page") OpenPage();
    else if (m == "hide") Toggle();
    else if (m == "standard") ToStandard();
    else if (m != null && m.StartsWith("groesse=") && Array.IndexOf(Sizes, m.Substring(8)) >= 0) { Set("groesse", m.Substring(8)); SetSize(m.Substring(8)); web.ZoomFactor = zoom; Place(); SavePos(); Tell(); }
    else if (m == "thema=Windows" || m == "thema=Hell" || m == "thema=Dunkel") { Set("thema", m.Substring(6)); Tell(); }
  }
  void Tell() { // Stand der Einstellungen an die Anzeige; alle Werte stammen aus festen Listen
    if (!loaded) return; string t = Get("thema", "Dunkel"), g = Get("groesse", "1"); if (Array.IndexOf(Sizes, g) < 0) g = "1";
    if (t != "Windows" && t != "Hell") t = "Dunkel";
    web.CoreWebView2.PostWebMessageAsJson("{\"groesse\":\"" + g + "\",\"thema\":\"" + t + "\",\"hell\":\"" + (t == "Hell" || t == "Windows" && WindowsLight ? 1 : 0) + "\",\"vordergrund\":\"" + (TopMost ? 1 : 0) + "\",\"autostart\":\"" + (AutoStart ? 1 : 0) + "\",\"standard\":\"" + (cfg.ContainsKey("x") ? 0 : 1) + "\"}");
  }
  static bool WindowsLight { get { using (var k = Registry.CurrentUser.OpenSubKey(@"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize")) return k != null && k.GetValue("AppsUseLightTheme") is int && (int)k.GetValue("AppsUseLightTheme") == 1; } }
  void OpenSettings() { Reveal(); if (loaded) web.CoreWebView2.PostWebMessageAsString("einst"); else openSettings = true; }
  void OpenPage() { Process.Start(new ProcessStartInfo(home.ToString()) { UseShellExecute = true }); }
  public void Reveal() { Show(); Activate(); }
  void Toggle() { if (Visible) Hide(); else { Show(); Activate(); } }

  void FillMenu() {
    menu.Items.Clear();
    Item(Visible ? "Ausblenden" : "Anzeigen", Toggle); Item("Einstellungen", OpenSettings); Item("Standardposition", ToStandard); menu.Items.Add(new ToolStripSeparator()); Item("Beenden", Close);
  }
  void Item(string t, Action a) { var i = new ToolStripMenuItem(t); i.Click += delegate { a(); }; menu.Items.Add(i); }
  bool AutoStart {
    get { using (var k = Registry.CurrentUser.OpenSubKey(RunKey)) return k != null && k.GetValue(RunName) as string == "\"" + Application.ExecutablePath + "\""; }
    set { using (var k = Registry.CurrentUser.CreateSubKey(RunKey)) { if (value) k.SetValue(RunName, "\"" + Application.ExecutablePath + "\""); else k.DeleteValue(RunName, false); } }
  }

  void SetSize(string z) { if (!double.TryParse(z, System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out zoom) || zoom < .5 || zoom > 3) zoom = 1; var r = new Point(Right, Bottom); Size = new Size((int)Math.Round(BaseW * zoom * dpi), (int)Math.Round(BaseH * zoom * dpi)); if (IsHandleCreated) { Location = new Point(r.X - Width, r.Y - Height); SavePos(); } }
  Point Standard { get { var d = Screen.PrimaryScreen.WorkingArea; int gap = (int)Math.Round(8 * dpi); return new Point(d.Right - Width - gap, d.Bottom - Height - gap); } } // unten rechts, gleicher Abstand wie das Frame-TV-Widget oben rechts
  void ToStandard() { Reveal(); Location = Standard; SavePos(); Tell(); }
  void Place() { // gespeicherte Position, sonst Standardposition; immer ganz sichtbar
    int x, y;
    var p = int.TryParse(Get("x", ""), out x) & int.TryParse(Get("y", ""), out y) ? new Point(x, y) : Standard;
    var a = Screen.FromRectangle(new Rectangle(p, Size)).WorkingArea; Location = new Point(Math.Max(a.Left, Math.Min(p.X, a.Right - Width)), Math.Max(a.Top, Math.Min(p.Y, a.Bottom - Height)));
  }
  void SavePos() { // die Standardposition wird nicht gespeichert, damit sie auch nach einem Bildschirmwechsel stimmt
    if (Location == Standard) { cfg.Remove("x"); cfg.Remove("y"); } else { cfg["x"] = Left.ToString(); cfg["y"] = Top.ToString(); } Save();
  }
  string CfgFile { get { return Path.Combine(dir, "einstellungen.txt"); } }
  string Get(string k, string d) { string v; return cfg.TryGetValue(k, out v) ? v : d; }
  void Set(string k, string v) { cfg[k] = v; Save(); }
  void Save() { var l = new List<string>(); foreach (var p in cfg) l.Add(p.Key + "=" + p.Value); try { File.WriteAllLines(CfgFile, l.ToArray()); } catch { } }

  static Icon MakeIcon() {
    using (var b = new Bitmap(32, 32)) { using (var g = Graphics.FromImage(b)) { g.SmoothingMode = SmoothingMode.AntiAlias; g.FillEllipse(new SolidBrush(Color.FromArgb(18, 58, 99)), 0, 0, 31, 31); g.FillEllipse(new SolidBrush(Color.FromArgb(255, 197, 61)), 8, 8, 15, 15); } return Icon.FromHandle(b.GetHicon()); }
  }
}
