# Worldfall 简体中文汉化

[打开下载目录](downloads/) · [查看本体版本和 SHA256](downloads/version.json) · [已发布的版本](https://github.com/linshi2048/Worldfall-Build/releases) · [反馈问题](https://github.com/linshi2048/Worldfall-Build/issues/new)

## 怎样拿到缺译清单并提交翻译

1. 在 [downloads](downloads/) 找到 **missing_cz.txt**，点开后选择 **Download raw file**。清单首行标明 DLL 版本和校验值。保留首行、英文原文和等号，只填写右侧的译文。
2. 翻译完成后，在同一目录选择 **Add file → Upload files**，用原文件名上传。选择新分支，向 main 提交 Pull Request。没有写入权限时先 Fork，再向上游发起 PR。
3. 查看 PR 的「核对译文与 DLL」结果。根据报错补齐或修正后，继续提交到同一分支。检查通过后由维护者确认翻译质量并合并。协作者直接提交到 main 时也会执行发布前核对。
4. 合并后重新核对。通过时系统把译文写回 cz.txt，移除 missing_cz.txt，在下载目录放出 **Worldfall-zh-CN.zip**，并在 Releases 中发布带版本号的安装包。

例如，将缺译清单里的这一行

    {0} wants {1} gold =

填成

    {0} wants {1} gold = {0}想要{1}金币

使用 UTF-8，每个 Key 一行。保留占位符及出现次数、字面量 `\n` 和成对的富文本标签。可以按中文语序调整占位符顺序。

## 如何判断当前进度

| 下载目录里的文件 | 用途 |
| --- | --- |
| [cz.txt](downloads/cz.txt) | 全量语言文件。优先沿用上一版相同英文 Key 的译文，其次采用 DLL 内置简中。也可以直接在这里校正译文 |
| [template.txt](downloads/template.txt) | 从 DLL 提取的全量英文 Key，右侧始终留空，供核对和从头翻译 |
| missing_cz.txt | 待翻译阶段提供，下载后填写并传回此文件 |
| Worldfall-zh-CN.zip | 核对通过后提供。解压到安装了 NeoModLoader 的 WorldBox 游戏目录下的 Mods 中 |

校验会对照当前 DLL、空白模板和完整译文的 Key，检查缺项、重复、冲突、空译文、占位符、换行符及标签。校验失败时保留清单。模板只检查 Key 和空白格式。语义、术语和人名由审核者判断。

## 维护者更新 DLL

- 网页上传时，[新建 Release](https://github.com/linshi2048/Worldfall-Build/releases/new)，创建对应本体版本的标签（如 v0.9.11），目标选 main，附件上传一个 Worldfall.dll 或一个包含该 DLL 的 Worldfall_NML.zip。上传完成后点击 **Publish release**。这个 Release 用来提交本体。
- 也可用 Git LFS 更新根目录的 Worldfall.dll 并推送至 main。

每次导入本体只提取语言资源、更新以上文本和版本记录，并撤下下载目录的旧汉化包。历史汉化版本保留在 Releases。即使全部词条都能继承，导入本体时也会等待审核。此时清单只有版本首行，维护者确认后可在工作流中选择 **Run workflow → publish**，仍须通过完整检查。

正式汉化标签和附件名包含 DLL 版本与汉化构建序号，例如 `v0.9.11-zh.12` 和 `Worldfall-v0.9.11-zh.12.zip`。请将带 `-zh.` 的标签留给汉化发布。

本地核对时先执行 `git lfs pull`，再执行 `python build.py check`。维护者可用 `python build.py extract` 重新提取，提取会重写缺译清单，请先保存正在编辑的译文。

Worldfall 由 s3cond2 开发。原作者的许可要求重新分发 DLL 或其他原始资源前取得书面授权。[官方网站](https://worldfall3d.com) · [原始许可](template/LICENSE.txt)
