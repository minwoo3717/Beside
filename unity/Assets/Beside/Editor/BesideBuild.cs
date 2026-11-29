using System;
using System.Diagnostics;
using System.IO;
using System.Linq;
using Beside.FurLab;
using Beside.Job;
using Beside.Metrics;
using Beside.UI;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEngine;
using UnityEngine.SceneManagement;
using Debug = UnityEngine.Debug;

namespace Beside.EditorTools
{
    /// <summary>
    /// Demo APK build: the scene file keeps its JobManager baseUrl (local Mock), only the build's copy of the scene gets
    /// the demo server. Menu "Beside/Build Demo APK" or scripts/build_demo_apk.ps1
    /// (-batchmode -quit -buildTarget Android -executeMethod Beside.EditorTools.BesideBuild.BuildDemoApk).
    /// Server: env BESIDE_BASE_URL, else <see cref="DefaultDemoBaseUrl"/>. On the phone a URL saved in the app
    /// (PlayerPrefs beside.baseUrl) still wins over the built-in one.
    /// </summary>
    public class BesideBuild : IProcessSceneWithReport
    {
        public const string DefaultDemoBaseUrl = "https://beside-team.duckdns.org";
        const string BaseUrlEnv = "BESIDE_BASE_URL";

        // Set only while BuildDemoApk runs BuildPipeline.BuildPlayer, so normal builds and Play mode are untouched.
        static bool demoBuilding;
        static string demoBaseUrl;

        public int callbackOrder => 0;

        [MenuItem("Beside/Build Demo APK")]
        public static void BuildDemoApk()
        {
            bool ok = false;
            try
            {
                ok = Build();
            }
            catch (Exception e)
            {
                Debug.LogError("[BesideBuild] FAILED " + e.Message);
            }
            if (!ok && Application.isBatchMode) EditorApplication.Exit(1);
        }

        static bool Build()
        {
            string env = Environment.GetEnvironmentVariable(BaseUrlEnv);
            string url = JobManager.NormalizeUrl(string.IsNullOrWhiteSpace(env) ? DefaultDemoBaseUrl : env);
            if (!url.StartsWith("https://"))
                Debug.LogWarning($"[BesideBuild] baseUrl is not https: {url} (Android blocks plain HTTP unless 'Allow downloads over HTTP' is on)");

            if (!BuildPipeline.IsBuildTargetSupported(BuildTargetGroup.Android, BuildTarget.Android))
                throw new BuildFailedException("Android 빌드 모듈이 없다. Unity Hub 에서 Android Build Support(OpenJDK·SDK/NDK 포함) 모듈 추가");
            // Switching platform here would reload the domain mid-build and drop the static demo flag.
            if (EditorUserBuildSettings.activeBuildTarget != BuildTarget.Android)
                throw new BuildFailedException("활성 플랫폼이 Android 가 아니다. -buildTarget Android 로 실행하거나 Build Profiles 에서 Android 로 바꾼다");

            string[] scenes = EditorBuildSettings.scenes.Where(s => s.enabled).Select(s => s.path).ToArray();
            if (scenes.Length == 0) throw new BuildFailedException("EditorBuildSettings 에 켜진 씬이 없다");

            string projectRoot = Path.GetDirectoryName(Application.dataPath);
            string sha = GitShortSha(projectRoot);
            string outDir = Path.Combine(projectRoot, "Builds");
            Directory.CreateDirectory(outDir);
            string outPath = Path.Combine(outDir, $"BesideApp-demo-{sha}.apk");

            var options = new BuildPlayerOptions
            {
                scenes = scenes,
                locationPathName = outPath,
                target = BuildTarget.Android,
                targetGroup = BuildTargetGroup.Android,
                options = BuildOptions.None,   // not a Development build
            };

            bool appBundle = EditorUserBuildSettings.buildAppBundle;
            BuildReport report;
            demoBaseUrl = url;
            demoBuilding = true;
            try
            {
                EditorUserBuildSettings.buildAppBundle = false;   // .apk, not .aab
                report = BuildPipeline.BuildPlayer(options);
            }
            finally
            {
                demoBuilding = false;
                demoBaseUrl = null;
                EditorUserBuildSettings.buildAppBundle = appBundle;
            }

            if (report.summary.result != BuildResult.Succeeded)
            {
                Debug.LogError($"[BesideBuild] FAILED result={report.summary.result} errors={report.summary.totalErrors}");
                return false;
            }
            long bytes = File.Exists(outPath) ? new FileInfo(outPath).Length : (long)report.summary.totalSize;
            Debug.Log($"[BesideBuild] ok path={outPath} size={bytes / (1024f * 1024f):F1}MB baseUrl={url} sha={sha}");
            return true;
        }

        public void OnProcessScene(Scene scene, BuildReport report)
        {
            if (report == null || !demoBuilding) return;   // Play mode or a normal build

            var roots = scene.GetRootGameObjects();
            var jobManagers = roots.SelectMany(r => r.GetComponentsInChildren<JobManager>(true)).ToArray();
            if (jobManagers.Length == 0) throw new BuildFailedException($"[BesideBuild] {scene.path}: JobManager 가 없다");
            foreach (var jm in jobManagers)
            {
                var so = new SerializedObject(jm);
                var prop = so.FindProperty("baseUrl");
                if (prop == null) throw new BuildFailedException("[BesideBuild] JobManager.baseUrl 필드를 찾지 못했다");
                prop.stringValue = demoBaseUrl;
                so.ApplyModifiedPropertiesWithoutUndo();   // the build's copy of the scene only, never saved
            }

            string on = string.Join(", ", roots
                .SelectMany(r => r.GetComponentsInChildren<MonoBehaviour>(true))
                .Where(c => (c is FurBenchmark || c is FpsOverlay || c is MainUIController) && c.enabled && c.gameObject.activeInHierarchy)
                .Select(c => $"{c.gameObject.name}/{c.GetType().Name}"));
            if (on.Length > 0)
                throw new BuildFailedException($"[BesideBuild] {scene.path}: 시연 빌드에서 꺼야 하는 컴포넌트가 켜져 있다: {on}");
        }

        static string GitShortSha(string workDir)
        {
            try
            {
                var psi = new ProcessStartInfo("git", "rev-parse --short HEAD")
                {
                    WorkingDirectory = workDir,
                    RedirectStandardOutput = true,
                    RedirectStandardError = true,
                    UseShellExecute = false,
                    CreateNoWindow = true,
                };
                using (var p = Process.Start(psi))
                {
                    string sha = p.StandardOutput.ReadToEnd().Trim();
                    p.WaitForExit(10000);
                    if (p.HasExited && p.ExitCode == 0 && sha.Length > 0) return sha;
                }
            }
            catch (Exception e)
            {
                Debug.LogWarning("[BesideBuild] git rev-parse failed: " + e.Message);
            }
            return "nogit";
        }
    }
}
