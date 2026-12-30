# Worldfall 简体中文汉化

[**下载汉化整合包**](https://github.com/linshi2048/Worldfall-Build/raw/refs/heads/main/downloads/Worldfall-zh-CN.zip) · [打开下载目录](downloads/) · [历史版本](https://github.com/linshi2048/Worldfall-Build/releases) · [报告新版或错译](https://github.com/linshi2048/Worldfall-Build/issues/new)

## 下载与翻译

| 直接下载 | 用途 |
| --- | --- |
| [Worldfall-zh-CN.zip](https://github.com/linshi2048/Worldfall-Build/raw/refs/heads/main/downloads/Worldfall-zh-CN.zip) | 完整安装包，包含 DLL、汉化框架和简中译文 |
| [cz.txt](https://github.com/linshi2048/Worldfall-Build/raw/refs/heads/main/downloads/cz.txt) | **翻译请下载这份**。包含当前版本全部英文 Key 和已有译文，补译后将它提交回原位置 |
| [missing_cz.txt](https://github.com/linshi2048/Worldfall-Build/raw/refs/heads/main/downloads/missing_cz.txt) | 只列缺译的 Key，适合选取一批任务 |
| [template.txt](https://github.com/linshi2048/Worldfall-Build/raw/refs/heads/main/downloads/template.txt) | 全部 Key 的空白模板，保留分组与注释，适合从头翻译 |
| [Worldfall.dll](https://github.com/linshi2048/Worldfall-Build/raw/refs/heads/main/Worldfall.dll) | 本次打包使用的原始 DLL |

安装 NeoModLoader，将整合包解压到 WorldBox 游戏目录下的 `Mods`，确认能找到 `Mods/S3COND2_WORLDFALL/mod.json`。游戏中只保留一份 Worldfall。

## 提交翻译

1. 下载 [cz.txt](https://github.com/linshi2048/Worldfall-Build/raw/refs/heads/main/downloads/cz.txt)，用 UTF-8 文本编辑器打开。也可以从缺译清单挑选词条，再到完整文件中查找相应英文原文。
2. 只改等号右侧，保留英文 Key、占位符（如 `{0}`）、标签和字面量 `\n`。可以只翻译几行。每个 Key 保留一行，例如 `{0} wants {1} gold = {0}想要{1}金币`。
3. 打开 [downloads 目录](downloads/)，选择 **Add file → Upload files**，把完整的 `cz.txt` 上传回原位置。选择新分支，向本仓库的 `main` 发起 Pull Request。没有写入权限时先 Fork，在自己的仓库里上传，再向上游提交 PR。
4. 检查 **Files changed**，确认只修改了预期词条。PR 合并后，工作流使用仓库中的 DLL 重新生成整合包、空白模板和缺译清单，更新本页下载目录并发布汉化 Release。

构建按英文 Key 匹配，优先使用 `downloads/cz.txt` 中的非空译文，其次使用 DLL 内置简中。两者都空时游戏显示英文。缺译清单和空白模板会自动生成，请将翻译提交到 [downloads/cz.txt](downloads/cz.txt)。

## 更新 Worldfall 本体

普通用户可以在 Issue 中提供版本和官方链接。维护者可以选择以下任一方式更新。

- **网页上传**。在 [新建 Release](https://github.com/linshi2048/Worldfall-Build/releases/new) 中创建新标签（如 `v0.9.11`），目标选择 `main`，上传一个 `Worldfall_NML.zip` 或 `Worldfall.dll`，上传完成后点 **Publish release**。压缩包中应恰好有一个 Worldfall.dll。工作流会同步根目录 DLL，后续翻译合并继续用这一版。
- **Git LFS 推送**。安装 Git LFS，执行 `git lfs install` 和 `git pull --ff-only`，覆盖根目录的 `Worldfall.dll`，提交到 main。普通版和 NML 版 DLL 均可使用，整合包依赖 NeoModLoader。

汉化发布标签使用 `v本体版本-zh.构建序号`，包含 `-zh.` 的标签仅用于构建结果。首次在 Fork 中运行时，启用 GitHub Actions 并允许工作流写入仓库内容。下载目录保留最新版本，旧版本见 [Releases](https://github.com/linshi2048/Worldfall-Build/releases)。

本地构建时，先运行 `git lfs pull`，再执行 `python build.py`。也可用 `python build.py ../Worldfall_NML.zip` 指定压缩包，结果位于 `dist/`。

Worldfall 由 s3cond2 开发。原作者的许可要求重新分发 DLL 或其他原始资源前取得书面授权。[官方网站](https://worldfall3d.com) · [原始许可](template/LICENSE.txt)
