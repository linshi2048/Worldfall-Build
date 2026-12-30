# Worldfall 简体中文汉化

这里维护 Worldfall 的简体中文译文和 NeoModLoader（NML）加载脚本。构建时保留原始 DLL，按英文原文匹配译文，生成可放入 WorldBox 的整合包。

| 我想做什么 | 从哪里开始 |
| --- | --- |
| 下载汉化包 | [查看构建记录](https://github.com/linshi2048/Worldfall-Build/actions/workflows/build.yml) |
| 报告新版或错译 | [新建 Issue](https://github.com/linshi2048/Worldfall-Build/issues/new) |
| 贡献翻译 | [编辑简中译文](template/lang/cz.txt)，向 `main` 提交 Pull Request（PR） |
| 更新 Worldfall 本体 | [维护者更新步骤](#维护者如何更新本体) |

## 从新版 DLL 到汉化发布

**当前构建结果保存在 Actions 的 Artifacts 中。** 发布 Release 可以触发构建。自动创建汉化 Release、导出全量空白模板和自动检查翻译 PR 属于后续计划。

| 阶段 | 当前操作 | 计划中的自动发布流程 |
| --- | --- | --- |
| 1. 提交新版 | 社区成员通过 Issue 提供官方链接和版本号，维护者核对后更新 DLL | 记录版本及 SHA256，后续翻译更新沿用这份 DLL |
| 2. 生成预览 | Actions 生成整合包和缺译清单 | 自动发布预览版，如 `v0.9.11-zh.0`，附整合包、全量空白模板、合并译文和缺译清单 |
| 3. 翻译与审核 | 贡献者提交译文 PR，维护者检查并合并 | PR 自动检查重复 Key、占位符和标签，报告出错行及翻译进度 |
| 4. 合并后重建 | 译文合入 `main` 后，Actions 用仓库根目录的 DLL 重新打包 | 自动发布 `v0.9.11-zh.1`，后续合并依次发布 `zh.2`、`zh.3`。下次更新本体时从 `zh.0` 开始 |

## 下载和安装

1. 登录 GitHub，打开 [Actions 构建记录](https://github.com/linshi2048/Worldfall-Build/actions/workflows/build.yml)，选择所需版本的成功记录。打开 **Artifacts → Worldfall-zh-CN**，下载并解压。
2. 里面的 `Worldfall-版本号-zh-CN.zip` 是安装包，旁边的 `missing_cz.txt` 供翻译人员使用。构建产物保留 30 天。
3. 安装 NeoModLoader，将内层安装包解压到 WorldBox 游戏目录下的 `Mods`。确认文件路径为 `Mods/S3COND2_WORLDFALL/mod.json`。普通版和 NML 版 DLL 使用这个汉化框架时都需要 NeoModLoader，游戏中只保留一份 Worldfall。

## 如何贡献翻译

可以只翻译几行。发现错译时，也可以在 Issue 里附上版本、英文原文、当前译文和建议译法。游戏截图有助于判断对话语境。

### 选对文件

| 文件 | 用途 |
| --- | --- |
| [template/lang/cz.txt](template/lang/cz.txt) | 仓库维护的简中译文。**翻译 PR 改这个文件** |
| `missing_cz.txt` | 当前构建中仍然缺译的 Key，适合分批补译 |
| 安装包内的 `S3COND2_WORLDFALL/lang/cz.txt` | 按该版 DLL 的原始顺序合并后的完整语言文件，可查分组和占位符注释 |
| `template.txt`（计划提供） | 包含该版全部英文 Key，所有译文留空，保留分组与注释，适合从头本地化 |

构建优先使用仓库中与英文 Key 完全匹配的非空译文，其次使用 DLL 内置简中。两处都空时，游戏显示英文。英文原文发生变化时，请按新版 Key 重新核对译文。

### 提交一个翻译 PR

1. 从对应版本的 `missing_cz.txt` 选词条，在安装包内的语言文件中查看上下文。
2. 打开 [仓库译文](template/lang/cz.txt)，点击铅笔编辑。没有写入权限时按 GitHub 提示 Fork。按英文原文搜索，已有 Key 就修改右侧译文，缺少的 Key 就把填好的整行加入对应分组。
3. 用 UTF-8 保存，保留左侧英文、大小写和分隔符。每行一条，保留 `{0}`、`{1}` 等占位符及出现次数，可以按中文语序调整位置。保留字面量 `\n` 和成对的 `<color=…>…</color>`、`<b>…</b>` 标签。
4. 提交到新分支，向本仓库的 `main` 发起 PR。标题写明版本和翻译范围，例如「0.9.11 补译交易对话」。在 **Files changed** 中确认只改了目标词条。维护者审核合并后，到 Actions 查看新构建。

例如，缺译清单中的一行是

```text
{0} wants {1} gold =
```

提交到仓库译文时写成

```text
{0} wants {1} gold = {0}想要{1}金币
```

## 维护者如何更新本体

**要让后续翻译 PR 自动沿用新版，请先更新 `main` 根目录的 `Worldfall.dll`。** 网页 Release 附件只用于该次构建，发布附件不会同步替换仓库中的 DLL。

### 长期更新用 Git LFS

安装 Git LFS，在仓库根目录执行以下命令。普通版和 NML 版都使用文件名 `Worldfall.dll`。

```powershell
git lfs install
git switch main
git pull --ff-only
# 将新版 DLL 复制到仓库根目录，覆盖 Worldfall.dll
git add Worldfall.dll
git lfs ls-files
git commit -m "更新 Worldfall 本体"
git push origin main
```

推送后查看 Actions 日志，核对 DLL 的 SHA256 和安装包版本。合并译文后可用相同的 SHA256 确认两次构建采用了同一份本体。手动选择 **Run workflow** 也会使用 `main` 中的 DLL。

### 网页上传单次构建

1. 打开 [新建 Release](https://github.com/linshi2048/Worldfall-Build/releases/new)，创建一个新标签，目标选 `main`。
2. 上传一个 `Worldfall_NML.zip` 或一个 `Worldfall.dll`。压缩包中应恰好有一个 `Worldfall.dll`。等附件上传完成再点 **Publish release**。
3. 在 Actions 中打开该标签对应的运行记录，下载产物。要用该附件和最新译文再打一次包，打开原记录，选择 **Re-run all jobs**。

## 本地构建

在仓库根目录用 Python 3 执行以下任一命令，结果保存到 `dist/`。使用仓库中的 DLL 前，先执行 `git lfs pull` 下载本体。

```powershell
python build.py
python build.py ../Worldfall_NML.zip
```

Worldfall 由 s3cond2 开发。原作者的许可要求重新分发 DLL 或其他原始资源前取得书面授权。[官方网站](https://worldfall3d.com) · [原始许可](template/LICENSE.txt)
