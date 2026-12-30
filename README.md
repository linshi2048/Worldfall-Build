# Worldfall 简中整合包

## 网页上传

打开 [新建 Release](https://github.com/linshi2048/Worldfall-Build/releases/new)，创建一个新标签（如 v0.9.11），目标分支选 main，附件上传一个 Worldfall_NML.zip 或 Worldfall.dll，然后点击 Publish release。每次使用新的标签。工作流只读取这次发布的附件，保留仓库中的框架和译文。重新构建该附件请在对应 Actions 记录里点 Re-run all jobs。

## Git 推送

把普通版或 NML 版的 Worldfall.dll 放到仓库根目录，覆盖原文件。首次使用先安装 Git LFS 并执行 git lfs install。推送到 main 或通过 Run workflow 手动触发时使用仓库中的 DLL。

```powershell
git pull --ff-only
# 将新版 Worldfall.dll 复制到当前目录
git add Worldfall.dll
git commit -m "更新 Worldfall"
git push
```

## 下载

进入 Actions → Worldfall 简中整合包 → 对应的成功记录 → Artifacts，下载 Worldfall-zh-CN。解开外层压缩包，将里面的 Worldfall-版本号-zh-CN.zip 解压到 WorldBox 的 Mods 目录。两个版本都需要 NeoModLoader。游戏中只保留一份 Worldfall。

构建会按英文原文匹配 template/lang/cz.txt，优先沿用已有译文，再使用 DLL 自带的简中。缺译时游戏显示英文，清单见 missing_cz.txt。补译时把填好的行追加到 template/lang/cz.txt 并提交，保留占位符和标签。构建产物保留 30 天，可在 Actions 手动重建。

本地执行 python build.py 可在 dist 生成同样的文件。仅供私有使用，授权条款见 template/LICENSE.txt。
