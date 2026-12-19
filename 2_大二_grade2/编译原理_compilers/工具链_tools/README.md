# 工具链（工具链_tools）

## 先用哪一套？

- **Windows 原生环境**：优先用 [`FlexBison工具_2021/`](FlexBison工具_2021/) 里的 `FlexBison_2021.zip`（flex 2.6.4 + bison 3.7，内含 m4 与运行库），按其中 `README_使用说明.md` 解压并设置环境变量。
- **WSL / Linux 环境（推荐，也是实验验证实际使用的环境）**：直接用 apt 安装系统包，见下文“Linux 验证环境”。

> 教师原包中的旧版 Flex 2.5.4 已从日常资料中移除；如确实需要，它仍保存在 `原始归档_archives/原始压缩包_source-archives/lab1.zip` 中。

## Flex/Bison Windows 工具包（FlexBison工具_2021）

| 文件 | 说明 |
| --- | --- |
| [`FlexBison_2021.zip`](FlexBison工具_2021/FlexBison_2021.zip) | 原始 Windows 工具包（flex 2.6.4 + bison 3.7 + m4 + DLL + bison data） |
| [`README_使用说明.md`](FlexBison工具_2021/README_使用说明.md) | 解压与环境变量配置说明 |
| [`原始说明_readme-original.txt`](FlexBison工具_2021/原始说明_readme-original.txt) | 包内 `readme.txt` 的 UTF-8 转写 |

## Linux 验证环境（2026-12-19 整理时使用）

Windows 宿主机不直接安装 flex、bison、clang。本次在 WSL Ubuntu 22.04 中安装并使用：

```bash
sudo apt-get update
sudo apt-get install -y flex bison clang llvm
```

当时版本：`flex 2.6.4`、`bison 3.8.2`、`gcc 11.4`、`clang 14.0.0`、`lli 14.0.0`。实际构建命令见各实验的 `README.md` 与 `验证_verification/`；未来环境版本更新时命令思路不变，若平台不同请以当学期要求为准。
