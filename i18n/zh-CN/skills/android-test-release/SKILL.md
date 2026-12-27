---
name: android-test-release
description: 为 Android 应用制作新的测试版或发布文件（AAB），并做好上传准备，包括更新版本号、构建、覆盖安装旧版、签名文件夹和版本说明。用户要求制作封闭测试文件，或准备上传到 Google Play 管理中心的新版本时使用。
---

# 制作 Android 测试版

如果项目已有构建和检查命令，就用现有的。签名密码由用户输入，上传到管理中心也由用户完成。

## 1. 版本与检查

1. `versionCode` 每次上传都必须增大，要超过已上传的编号和已构建但未上传的编号。同时修改 `versionName`，以及其他写有版本号的文件。
2. 运行全部检查。只要有一项失败，就不要构建。
3. 如果应用内嵌网页，先重新打包网页。忘了这一步，装进去的就是旧页面。

## 2. 构建并查看内容

用 `./gradlew bundleRelease assembleRelease` 构建，然后检查内容。

```
python <技能文件夹>/scripts/release_kit.py check app-release.aab --package com.a.b --version 1.2.0 --code 12 --ids 广告ID文件 --notes 版本说明.txt
```

- `--ids`：检查正式广告 ID 是否齐全，是否混入 Google 测试 ID。不会显示 ID。没有广告时省略。
- 版本说明按 `<zh-CN>` 一行、正文、`</zh-CN>` 一行的顺序写，每种语言最多 500 个字符。只写用户能感受到的变化，按钮名称使用该语言界面上的说法。

## 3. 覆盖安装旧版

只看调试版，会漏掉代码压缩后的正式版才有的问题。

1. 用调试密钥（`~/.android/debug.keystore`）对发布版 APK 执行 `apksigner sign`。`apksigner verify` 通过后才算签名成功。
2. 在模拟器上安装旧版并留下记录，再覆盖安装新版。使用 `android-emulator` 技能。
3. 检查记录是否保留、本次修改的界面，以及重新启动。

含正式广告 ID 的文件只在模拟器上测试。在真机上点击自己的广告，可能被视为无效点击。

## 4. 制作签名文件夹

```
python <技能文件夹>/scripts/release_kit.py kit app-release.aab 输出文件夹 --name myapp-1.2.0-12 --key ~/keys/upload.jks --notes 版本说明.txt
```

- 用户运行 `sign.bat`（Windows）或 `sign.sh`，并自己输入密码。不要在对话中索要密码。
- 只有该应用从未上传过时，才加 `--new-key`。用其他密钥签名的文件会被管理中心拒绝。
- 不会覆盖已有的文件夹，因为里面可能有已签名的文件。

## 5. 避免测试者点击正式广告

AdMob 的应用测试需要按版本分别开启。做好新版本后，询问是否添加。开启期间没有收入，所以不要添加正式发布的版本。[AdMob 帮助](https://support.google.com/admob/answer/17080939)

## 6. 汇报

依次说明文件夹位置和用户要做的事，并区分已确认和未能确认的内容。把版本、编号和下一个编号写进项目记录。
