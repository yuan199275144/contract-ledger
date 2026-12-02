using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Net;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using System.Windows.Forms;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;

[assembly: System.Reflection.AssemblyTitle("个人合同台账")]
[assembly: System.Reflection.AssemblyProduct("个人合同台账")]
[assembly: System.Reflection.AssemblyVersion("1.1.10.0")]
[assembly: System.Reflection.AssemblyFileVersion("1.1.10.0")]

namespace PersonalLedger
{
    internal static class Program
    {
        internal const string Title = "个人合同台账";
        internal static readonly string UserDir = Path.Combine(
            Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "ContractLedger");

        [DllImport("user32.dll", CharSet = CharSet.Unicode)]
        private static extern IntPtr FindWindow(string className, string windowName);
        [DllImport("user32.dll")] private static extern bool SetForegroundWindow(IntPtr window);
        [DllImport("user32.dll")] private static extern bool IsIconic(IntPtr window);
        [DllImport("user32.dll")] private static extern bool ShowWindow(IntPtr window, int command);

        [STAThread]
        private static void Main()
        {
            bool first;
            using (var mutex = new Mutex(true, @"Local\PersonalContractLedgerWindow_v1", out first))
            {
                if (!first)
                {
                    var window = FindWindow(null, Title);
                    if (IsIconic(window)) ShowWindow(window, 9);
                    if (window != IntPtr.Zero) SetForegroundWindow(window);
                    return;
                }
                Application.EnableVisualStyles();
                Application.SetCompatibleTextRenderingDefault(false);
                try
                {
                    var dataDir = SelectDataDirectory();
                    if (dataDir != null) Application.Run(new LedgerWindow(dataDir));
                }
                catch (Exception ex)
                {
                    MessageBox.Show(ex.Message, Title, MessageBoxButtons.OK, MessageBoxIcon.Error);
                }
            }
        }

        private static string SelectDataDirectory()
        {
            // An explicit path is also useful for opening a separate copy of the ledger.
            var external = Environment.GetEnvironmentVariable("CONTRACT_LEDGER_DATA_DIR");
            if (!string.IsNullOrWhiteSpace(external)) return Path.GetFullPath(external);
            Directory.CreateDirectory(UserDir);
            var config = Path.Combine(UserDir, "data-location.txt");
            if (File.Exists(config))
            {
                var saved = File.ReadAllText(config).Trim();
                if (!Path.IsPathRooted(saved) || !Directory.Exists(saved))
                    throw new IOException("找不到已保存的数据目录，请接回原磁盘后重试。\n" + saved);
                return saved;
            }
            using (var picker = new FolderBrowserDialog())
            {
                var defaultPath = Path.Combine(UserDir, "Data");
                Directory.CreateDirectory(defaultPath);
                picker.Description = "选择保存合同台账和附件的专用文件夹。可直接确定，或在 D 盘新建文件夹。";
                picker.SelectedPath = defaultPath;
                if (picker.ShowDialog() != DialogResult.OK) return null;
                var selected = Path.GetFullPath(picker.SelectedPath);
                var install = AppDomain.CurrentDomain.BaseDirectory.TrimEnd(Path.DirectorySeparatorChar);
                if (selected.Equals(install, StringComparison.OrdinalIgnoreCase) ||
                    selected.StartsWith(install + Path.DirectorySeparatorChar, StringComparison.OrdinalIgnoreCase))
                    throw new IOException("请选择程序安装目录以外的数据文件夹。");
                File.WriteAllText(config + ".tmp", selected, new UTF8Encoding(false));
                File.Move(config + ".tmp", config);
                return selected;
            }
        }
    }

    internal sealed class LedgerWindow : Form
    {
        private readonly string dataDir;
        private readonly Label status = new Label();
        private readonly WebView2 browser = new WebView2();
        private readonly StringBuilder diagnostics = new StringBuilder();
        private Process backend;
        private bool closing;
        private Uri origin;

        internal LedgerWindow(string dataDir)
        {
            this.dataDir = dataDir;
            Text = Program.Title;
            StartPosition = FormStartPosition.CenterScreen;
            Size = new Size(1280, 830);
            MinimumSize = new Size(820, 570);
            Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath);
            status.Dock = DockStyle.Fill;
            status.TextAlign = ContentAlignment.MiddleCenter;
            status.Font = new Font("Microsoft YaHei UI", 12);
            status.Text = "正在打开合同台账…";
            Controls.Add(status);
            browser.Dock = DockStyle.Fill;
            Controls.Add(browser);
            status.BringToFront();
            Shown += async (sender, args) => await OpenApplication();
            FormClosing += (sender, args) => { closing = true; };
            FormClosed += (sender, args) => StopServer();
        }

        private async Task OpenApplication()
        {
            try
            {
                var random = new byte[32];
                using (var rng = RandomNumberGenerator.Create()) rng.GetBytes(random);
                var token = BitConverter.ToString(random).Replace("-", "");
                // The renderer needs its profile, but only navigation needs the local service.
                var serverReady = StartServer(token);
                await Task.WhenAll(serverReady, InitializeBrowser());
                if (closing) return;
                origin = await serverReady;
                if (backend.HasExited) throw new IOException("台账服务启动失败。");
                browser.CoreWebView2.Settings.IsStatusBarEnabled = false;
                browser.CoreWebView2.Settings.AreDevToolsEnabled = false;
                browser.CoreWebView2.NavigationStarting += (s, e) => {
                    Uri target;
                    if (!Uri.TryCreate(e.Uri, UriKind.Absolute, out target) ||
                        target.GetLeftPart(UriPartial.Authority) != origin.GetLeftPart(UriPartial.Authority))
                        e.Cancel = true;
                };
                browser.CoreWebView2.NewWindowRequested += (s, e) => { e.Handled = true; };
                browser.CoreWebView2.NavigationCompleted += (s, e) => {
                    if (e.IsSuccess) { browser.BringToFront(); browser.Focus(); }
                    else if (!closing) ErrorAndClose("台账页面加载失败：" + e.WebErrorStatus);
                };
                browser.CoreWebView2.Navigate(new Uri(origin, "#desktop_token=" + token).AbsoluteUri);
            }
            catch (WebView2RuntimeNotFoundException)
            {
                ErrorAndClose("此电脑缺少 Microsoft Edge WebView2 运行时。请安装微软的 x64 Evergreen 运行时后再打开台账。");
            }
            catch (Exception ex) { if (!closing) ErrorAndClose(ex.Message); }
        }

        private async Task InitializeBrowser()
        {
            var profile = Path.Combine(Program.UserDir, "WebView2");
            var environment = await CoreWebView2Environment.CreateAsync(null, profile);
            if (!closing) await browser.EnsureCoreWebView2Async(environment);
        }

        private async Task<Uri> StartServer(string token)
        {
            var root = AppDomain.CurrentDomain.BaseDirectory;
            var start = new ProcessStartInfo(Path.Combine(root, "runtime", "python.exe"), "-B -u desktop_server.py");
            start.WorkingDirectory = Path.Combine(root, "app");
            start.CreateNoWindow = true;
            start.UseShellExecute = false;
            start.RedirectStandardInput = start.RedirectStandardOutput = start.RedirectStandardError = true;
            start.StandardErrorEncoding = Encoding.UTF8;
            start.EnvironmentVariables["PYTHONIOENCODING"] = "utf-8";
            start.EnvironmentVariables["CONTRACT_LEDGER_DESKTOP_TOKEN"] = token;
            start.EnvironmentVariables["CONTRACT_LEDGER_DATA_DIR"] = dataDir;
            start.EnvironmentVariables["CONTRACT_LEDGER_FRONTEND_DIR"] = Path.Combine(root, "app", "frontend");
            backend = new Process { StartInfo = start, EnableRaisingEvents = true };
            backend.ErrorDataReceived += (s, e) => {
                if (e.Data == null) return;
                lock (diagnostics) {
                    if (diagnostics.Length > 16000) diagnostics.Remove(0, 8000);
                    diagnostics.AppendLine(e.Data);
                }
            };
            backend.Exited += (s, e) => {
                if (!closing && IsHandleCreated && !IsDisposed)
                    try { BeginInvoke((Action)(() => {
                        if (!closing && origin != null) ErrorAndClose("后台服务意外停止。");
                    })); } catch (InvalidOperationException) { }
            };
            backend.Start();
            backend.BeginErrorReadLine();
            var firstLine = backend.StandardOutput.ReadLineAsync();
            if (await Task.WhenAny(firstLine, Task.Delay(20000)) != firstLine)
                throw new TimeoutException("等待台账服务启动超时。");
            int port;
            if (!int.TryParse(await firstLine, out port) || port < 1 || port > 65535)
                throw new IOException("台账服务启动失败。");
            var local = new Uri("http://127.0.0.1:" + port + "/");
            var startupClock = Stopwatch.StartNew();
            while (true)
            {
                if (closing) return null;
                if (backend.HasExited) throw new IOException("台账服务启动失败。");
                if (startupClock.Elapsed > TimeSpan.FromSeconds(60)) throw new IOException("等待台账服务就绪超时。");
                var request = (HttpWebRequest)WebRequest.Create(new Uri(local, "api/health"));
                request.Proxy = null;
                try
                {
                    var pending = request.GetResponseAsync();
                    if (await Task.WhenAny(pending, Task.Delay(2000)) != pending) request.Abort();
                    using (var response = await pending) { }
                    break;
                }
                catch (WebException ex)
                {
                    if (ex.Response != null) ex.Response.Close();
                }
                await Task.Delay(150);
            }
            return local;
        }

        private void ErrorAndClose(string message)
        {
            if (closing) return;
            closing = true;
            lock (diagnostics) if (diagnostics.Length > 0) message += "\n\n" + diagnostics.ToString().Trim();
            MessageBox.Show(this, message, Program.Title, MessageBoxButtons.OK, MessageBoxIcon.Error);
            Close();
        }

        private void StopServer()
        {
            if (backend == null) return;
            try
            {
                if (!backend.HasExited) {
                    backend.StandardInput.Close();
                    if (!backend.WaitForExit(5000)) backend.Kill();
                }
            }
            catch (InvalidOperationException) { }
            finally { backend.Dispose(); }
        }
    }
}
