using System;
using System.IO;
using System.Reflection;
using HarmonyLib;
using NeoModLoader.api;
using UnityEngine;

namespace WorldfallLangPath
{
    /// <summary>
    /// Worldfall 译文路径中间层（纯源码形态，不产出 dll）。
    ///
    /// 目标：让 Worldfall 从 mod 自己的 lang 文件夹读译文，
    ///      而不是 %USERPROFILE%\AppData\LocalLow\mkarpenko\WorldBox\FirstPerson\lang。
    ///      不动 Worldfall.dll 一个字节，只加一个 Harmony postfix。
    ///
    /// ── mod 文件夹长这样 ────────────────────────────────────────────
    ///     mods\S3COND2_WORLDFALL\
    ///         mod.json                  NeoModLoader 靠它认这个 mod
    ///         icon.png
    ///         WorldfallLangPath.cs      ← 本文件，NML 启动时现场编译
    ///         lang\cz.txt               译文（cz = 简体中文）
    ///         Assemblies\Worldfall.dll  ← 本体，被挪进了子目录
    ///
    /// ── 为什么本体要进 Assemblies\ ──────────────────────────────────
    /// NML 判断「要不要编译源码」看的是 ModCompileLoadService.compileMod 这一句：
    ///     Directory.GetFiles(FolderPath).Any(f => f.EndsWith(".dll"))
    /// 只扫顶层、不递归。顶层只要有 .dll 就整包判定为已编译，源码直接跳过。
    /// 所以把 dll 挪进 Assemblies\ 子目录，顶层就干净了，源码才会被编译。
    ///
    /// 而 Assemblies\ 不是随便放的，它是 NML 的约定：
    ///     ModDependencyNode.GetAdditionReferences()  收集 <mod>\Assemblies\*.dll
    ///     compileMod 里的 LoadAddInc()               对它们挨个 Assembly.LoadFrom
    /// 编译时当引用、运行时真的加载。所以 Worldfall.dll 仍然会进 AppDomain。
    ///
    /// 唯一要补的一步：NML 只实例化「它自己编译出来的那个程序集」里的 IMod
    /// （NEOMOD 分支只加载 CompiledMods\&lt;UID&gt;.dll），Assemblies\ 里的不会被实例化。
    /// 所以下面 Bootstrap() 替它做这件事。
    ///
    /// ── 挂钩时序（很重要，别调换）──────────────────────────────────
    /// Lang.Folder 是 `private static string Folder => Path.Combine(Log.Folder, "lang");`
    /// 只有十几字节 IL，JIT 很可能把它内联进调用方（Load / Available / NameOf …）。
    /// 一旦被内联，事后打补丁就无效了。因此必须：
    ///     先 TryPatch()，确认挂上，再 Bootstrap() 启动本体。
    /// Update() 里就是这个顺序。
    /// </summary>
    public class LangPathMod : MonoBehaviour, IMod
    {
        private const string Tag = "[WorldfallLangPath] ";
        private const string HarmonyId = "xingyao.worldfall.langpath";
        private const string WorldfallDll = "Worldfall.dll";

        // ---- IMod 三件套 ----
        private ModDeclare _declare;
        public ModDeclare GetDeclaration() { return _declare; }
        public GameObject GetGameObject() { return gameObject; }
        public string GetUrl() { return "https://worldfall3d.com"; }

        // ---- 静态状态：Harmony postfix 是静态方法，只能用静态字段 ----
        private static string _modFolder;
        private static Type _langType;
        private static bool _patched;          // 补丁是否已挂上
        private static bool _booted;           // 本体是否已启动
        private static bool _gaveUpWaiting;    // 等 Lang 超时，强行启动
        private static float _deadline = -1f;
        private static string _picked;         // 选中的 lang 目录（null = 还没找到）
        private static bool _searched;         // 已扫过一轮且没找到
        private static bool _reloaded;
        private static float _nextRetry;

        public void OnLoad(ModDeclare pModDecl, GameObject pGameObject)
        {
            _declare = pModDecl;
            _modFolder = pModDecl.FolderPath;

            // Worldfall 可能先加载也可能后加载：事件 + 轮询两条路都铺上
            AppDomain.CurrentDomain.AssemblyLoad += OnAssemblyLoad;
        }

        private void OnAssemblyLoad(object sender, AssemblyLoadEventArgs e)
        {
            TryPatch();
        }

        private void Update()
        {
            // ── 第一步：先把补丁挂上，再谈启动本体 ──
            // 注意：超时后不 return，先去启动本体，但下一帧还会回来继续 TryPatch，
            // 免得「Lang 晚到」这种情况被永久放弃。
            if (!_patched)
            {
                TryPatch();
                if (!_patched)
                {
                    if (_deadline < 0f) _deadline = Time.unscaledTime + 15f;
                    if (Time.unscaledTime < _deadline) return;   // 继续等 FirstPerson.Lang 出现
                    if (!_gaveUpWaiting)
                    {
                        _gaveUpWaiting = true;
                        Debug.LogWarning(Tag + "FirstPerson.Lang still not visible; starting Worldfall now, will keep retrying the hook.");
                    }
                }
            }

            // ── 第二步：启动本体（此刻 GameObject 已被 NML 激活，AddComponent 会立刻走 Awake）──
            if (!_booted)
            {
                _booted = true;
                Bootstrap();
            }

            // ── 第三步：等 lang 目录 / 首次重载 ──
            if (_picked == null)
            {
                // 允许玩家进游戏之后再建 lang 文件夹，隔几秒重扫
                if (Time.unscaledTime >= _nextRetry)
                {
                    _searched = false;
                    _nextRetry = Time.unscaledTime + 3f;
                }
                return;
            }

            if (!_reloaded)
            {
                _reloaded = true;
                ReloadLang();
                Debug.Log(Tag + "Worldfall now reads lang/*.txt from: " + _picked);
            }
        }

        // ==================== 把 Assemblies\ 里的 Worldfall 拉起来 ====================

        private void Bootstrap()
        {
            if (string.IsNullOrEmpty(_modFolder)) return;

            string inAssemblies = Path.Combine(_modFolder, "Assemblies", WorldfallDll);
            string atTopLevel = Path.Combine(_modFolder, WorldfallDll);

            // 只有「源码形态」才需要我们自己拉。
            // 如果 Worldfall.dll 就在顶层，说明是 dll 形态，NML 自己会实例化，别插手。
            if (!File.Exists(inAssemblies) || File.Exists(atTopLevel)) return;

            Assembly wf = FindWorldfallAssembly();
            if (wf == null)
            {
                try
                {
                    wf = Assembly.LoadFrom(inAssemblies);
                    Debug.Log(Tag + "loaded Assemblies\\" + WorldfallDll + " ourselves (NML had not).");
                }
                catch (Exception ex)
                {
                    Debug.LogError(Tag + "cannot load " + inAssemblies + ": " + ex.Message);
                    return;
                }
            }

            // 照 NML 的规矩来：找一个 MonoBehaviour + IMod 的类型，AddComponent 再 OnLoad
            Type[] types;
            try { types = wf.GetTypes(); }
            catch (ReflectionTypeLoadException ex) { types = ex.Types; }

            for (int i = 0; i < types.Length; i++)
            {
                Type t = types[i];
                if (t == null || t.IsAbstract || !t.IsSubclassOf(typeof(MonoBehaviour))) continue;
                if (t.GetInterface("IMod") == null) continue;

                try
                {
                    IMod mod = (IMod)gameObject.AddComponent(t);
                    if (mod == null) continue;
                    mod.OnLoad(_declare, gameObject);
                    Debug.Log(Tag + "started " + t.FullName + " from Assemblies\\" + WorldfallDll);
                    return;
                }
                catch (Exception ex)
                {
                    Debug.LogError(Tag + "failed to start " + t.FullName + ": " + ex);
                }
            }

            // 兜底：没有 IMod 入口就直接挂游戏原生那个入口类
            Type native = wf.GetType("FirstPerson.WorldBoxMod", false);
            if (native != null)
            {
                try
                {
                    gameObject.AddComponent(native);
                    Debug.Log(Tag + "started FirstPerson.WorldBoxMod directly.");
                }
                catch (Exception ex)
                {
                    Debug.LogError(Tag + "failed to start FirstPerson.WorldBoxMod: " + ex);
                }
            }
            else
            {
                Debug.LogError(Tag + "no IMod entry found inside " + WorldfallDll);
            }
        }

        /// <summary>
        /// 找 Worldfall 那个程序集。不靠文件名也不靠程序集名 ——
        /// 谁定义了 FirstPerson.Lang / WorldfallNml.WorldfallMod 就是它，
        /// 这样 Worldfall 改名或被重打包也不会失效。
        /// </summary>
        private static Assembly FindWorldfallAssembly()
        {
            Assembly[] all = AppDomain.CurrentDomain.GetAssemblies();
            for (int i = 0; i < all.Length; i++)
            {
                try
                {
                    if (all[i].GetType("FirstPerson.Lang", false) != null) return all[i];
                    if (all[i].GetType("WorldfallNml.WorldfallMod", false) != null) return all[i];
                }
                catch { }
            }
            return null;
        }

        // ============================ 打补丁 ============================

        private static void TryPatch()
        {
            if (_patched) return;

            Type lang = FindLangType();
            if (lang == null) return;                       // Worldfall 还没加载

            // Lang 是 internal、Folder 是 private static，一律用 NonPublic 找
            MethodInfo getter = lang.GetMethod(
                "get_Folder",
                BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic);

            if (getter == null)
            {
                _patched = true;
                Debug.LogWarning(Tag + "FirstPerson.Lang.get_Folder not found - Worldfall version changed?");
                return;
            }

            try
            {
                var harmony = new Harmony(HarmonyId);
                harmony.Patch(getter, postfix: new HarmonyMethod(
                    typeof(LangPathMod).GetMethod(
                        "FolderPostfix",
                        BindingFlags.Static | BindingFlags.NonPublic)));
            }
            catch (Exception ex)
            {
                _patched = true;
                Debug.LogError(Tag + "hook failed: " + ex);
                return;
            }

            _patched = true;
            _langType = lang;

            string hit = PickLangFolder();
            if (hit != null)
            {
                _reloaded = true;
                ReloadLang();
                Debug.Log(Tag + "hooked. lang folder -> " + hit);
            }
            else
            {
                Debug.Log(Tag + "hooked. no lang folder yet, keeping Worldfall's own path. Expected: "
                               + Path.Combine(_modFolder ?? "?", "lang"));
            }
        }

        /// <summary>postfix：mod 目录里真有译文时才顶替返回值，否则原样放行。</summary>
        private static void FolderPostfix(ref string __result)
        {
            string hit = PickLangFolder();
            if (!string.IsNullOrEmpty(hit)) __result = hit;
        }

        /// <summary>让 Worldfall 丢掉已加载的语言，下一次 Tick 就会重读。</summary>
        private static void ReloadLang()
        {
            if (_langType == null) return;
            try
            {
                MethodInfo reload = _langType.GetMethod(
                    "Reload",
                    BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic);
                if (reload != null) reload.Invoke(null, null);
            }
            catch (Exception ex)
            {
                Debug.LogWarning(Tag + "Reload() failed: " + ex.Message);
            }
        }

        private static Type FindLangType()
        {
            Assembly[] all = AppDomain.CurrentDomain.GetAssemblies();
            for (int i = 0; i < all.Length; i++)
            {
                try
                {
                    Type t = all[i].GetType("FirstPerson.Lang", false);
                    if (t != null) return t;
                }
                catch { }
            }
            return null;
        }

        // ============================ 找目录 ============================

        private static string PickLangFolder()
        {
            if (_picked != null) return _picked;
            if (_searched) return null;

            string manual = ManualPath();
            if (IsUsable(manual)) return Hit(manual);

            if (!string.IsNullOrEmpty(_modFolder))
            {
                // 1) <mod>\lang
                string beside = Path.Combine(_modFolder, "lang");
                if (IsUsable(beside)) return Hit(beside);

                // 2) mod 同级目录的 lang（mods\lang）
                string parent = Path.GetDirectoryName(_modFolder);
                if (!string.IsNullOrEmpty(parent))
                {
                    string shared = Path.Combine(parent, "lang");
                    if (IsUsable(shared)) return Hit(shared);
                }
            }

            _searched = true;
            return null;
        }

        private static string Hit(string dir)
        {
            _picked = dir;
            return dir;
        }

        /// <summary>目录存在，并且里面至少有一个 .txt，才算能用。</summary>
        private static bool IsUsable(string dir)
        {
            if (string.IsNullOrEmpty(dir)) return false;
            try
            {
                return Directory.Exists(dir) && Directory.GetFiles(dir, "*.txt").Length > 0;
            }
            catch { return false; }
        }

        /// <summary>&lt;mod&gt;\langpath.txt 里第一行非空、非 # 的路径。优先级最高。</summary>
        private static string ManualPath()
        {
            if (string.IsNullOrEmpty(_modFolder)) return null;
            string f = Path.Combine(_modFolder, "langpath.txt");
            try
            {
                if (!File.Exists(f)) return null;
                string[] lines = File.ReadAllLines(f);
                for (int i = 0; i < lines.Length; i++)
                {
                    string s = lines[i].Trim();
                    if (s.Length == 0 || s.StartsWith("#")) continue;
                    return s;
                }
            }
            catch { }
            return null;
        }
    }
}
