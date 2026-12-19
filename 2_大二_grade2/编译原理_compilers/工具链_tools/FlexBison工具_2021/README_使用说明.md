# Flex/Bison Windows 工具包（2021）

`FlexBison_2021.zip` 是课程资料中的 Windows 便携工具包：Cygwin 下的 **bison 3.7 + flex 2.6.4**，仅可在 64 位 Windows 上运行（Windows 7/10 等）。解压后有 `bin/`、`data/` 两个目录和 `readme.txt`。

原始说明（由 GBK 编码的 `readme.txt` 转写）：

1. 将压缩包解压到某个目录，例如 `c:\bison`，使该目录下有 `bin`、`data` 等子目录；
2. 修改用户/系统环境变量，将 `c:\bison\bin` 加入 `PATH`；
3. 新增用户/系统环境变量 `BISON_PKGDATADIR`，值设为 `c:\bison\data`；
4. 新增用户/系统环境变量 `M4`，值设为 `c:\bison\bin\m4.exe`。

之后在命令行中可以使用 `bison` 和 `flex`。本目录保留原始 zip 以保证相对目录结构不被破坏；编码后原文另存为 `原始说明_readme-original.txt`。

> 本仓库的代码验证是在 WSL Ubuntu 22.04 中用系统包 `flex 2.6.4`、`bison 3.8.2` 完成的，不依赖此 Windows 工具包。若你使用 Windows 原生环境，可使用本 zip；若使用 WSL，直接 `sudo apt-get install flex bison` 即可（见 `工具链_tools/README.md`）。
