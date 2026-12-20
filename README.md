<h1 align="center" style="color:lightblue">ScholarWuKong-In-UESTC</h1>

<p align="center"><sub>电子科技大学（UESTC）软件工程专业 · 课程资料、实验与复习整理</sub></p>

<details>
  <summary><u>目录</u></summary>
  <ul>
    <li><a href="#00">00 前言</a></li>
    <li><a href="#01">01 声明</a></li>
    <li><a href="#02">02 使用方法</a></li>
    <li><a href="#03">03 仓库结构</a></li>
    <li><a href="#04">04 参与贡献</a></li>
    <li><a href="#05">05 其他</a></li>
  </ul>
</details>

<h2 align="center" style="color:lightgreen" id="00">00 前言</h2>

欢迎来到本仓库！如果这里的资料对你有帮助，欢迎点个 Star。

来到一所大学，从第一次接触一门课，到一门一门把它们学完，我们总会收集许多资料和情报：有的来自老师的课件和课堂，有的来自教材、往年题和学长学姐的分享，还有的来自自己踩过坑之后的总结。但真正要用的时候，它们往往散落在不同的群文件、网盘和压缩包里；有些资料找得到，却未必知道哪一份才是最新的；有些经验当时记得，过段时间就淡忘了。

我曾经花了不少时间收集、整理、试错，也得到过很多人的帮助。于是我想，如果把已经整理好的内容放在一个公开、可检索、能持续补充的地方，后来的人也许就能少走一些弯路。这个仓库不一定完整，也带有个人视角的取舍；但如果能帮你更快找到一门课的课件，或者在某个实验卡住时提供一个可运行的参考，它就值得存在。

仓库结构参考了 [Fux-i/Learning-In-UESTC](https://github.com/Fux-i/Learning-In-UESTC)，也受到 [浙江大学课程攻略共享计划](https://github.com/QSCTech/zju-icicles) 的启发。欢迎阅读、使用、纠错，也欢迎把你的资料补进来。

<h2 align="center" style="color:lightgreen" id="01">01 声明</h2>

- 本仓库是个人维护的课程资料整理，**不是电子科技大学或软件工程学院的官方仓库**，也不代表任课教师的意见。
- 资料主要来自课堂课件、教师发放材料、公开网络与同学分享。教材、课件、试题和习题答案的版权归原作者或任课教师所有；我会尽量保留来源说明，但无法保证每份资料的原始出处都完全准确。
- 本仓库内容仅用于学习交流，**完全免费，禁止用于商业用途**。如果你是哪份资料的作者且不希望它被公开，请通过 Issues 联系，我会尽快处理。
- 仓库中的公开实验报告为**匿名版**，不含真实姓名、学号等个人信息；带身份信息的个人提交副本保存在本机被 `.gitignore` 忽略的 `2_大二_grade2/编译原理_compilers/iCoding提交_*_private/` 目录（不进入 Git 历史，不随本仓库公开，也不上传到 GitHub）。
- 资料可能存在错误、过时或与当前学期要求不一致的地方，请以任课教师、课程平台和当学期通知为准。发现错漏欢迎提 Issue 或 PR。

<h2 align="center" style="color:lightgreen" id="02">02 使用方法</h2>

- 仓库按 `年级 → 课程 → 资料类型` 组织，例如：
  - `2_大二_grade2/`
    - `编译原理_compilers/`
      - `学习资料_docs/`：教材、课件、复习资料、习题答案
      - `实验作业_labs/`：五个实验的源码、报告与验证
      - `工具链_tools/`、`原始归档_archives/`
- **先读 README**：每个顶层目录和课程目录下都有 `README.md`，里面有更具体的目录说明、文件索引和注意事项。
- **在线查看**：在 GitHub 网页上直接点进文件即可预览；PDF、图片等通常可以直接查看，较大的课件或 Office 文件可能需要下载后打开。
- **下载单个文件**：在网页中打开文件后，点右上角的下载按钮。
- **下载整个仓库**：
  ```bash
  git clone https://github.com/ScholarWuKong/ScholarWuKong-In-UESTC.git
  ```
  如果只需要某一门课，也可以进入对应目录后使用 GitHub 的 “Download ZIP”，或在 clone 后只复制需要的文件夹。
- **第一次打开，不知道从哪里看？**
  - 想了解大二课程：先看 [2_大二_grade2/README.md](2_大二_grade2/README.md)；
  - 想系统学习 / 复习编译原理：看 [编译原理_compilers/README.md](2_大二_grade2/编译原理_compilers/README.md) 和其中的 [学习资料索引](2_大二_grade2/编译原理_compilers/学习资料_docs/README.md)；
  - 想做实验或拆解代码：进入 [实验作业_labs/](2_大二_grade2/编译原理_compilers/实验作业_labs/)；每份报告都标注了验证口径与已知限制，不把本地测试结果当作官方成绩。
  - 想复习软件工程：看 [软件工程_software_engineering/README.md](2_大二_grade2/软件工程_software_engineering/README.md)；下载后用浏览器打开其中的 [期末复习工作台](2_大二_grade2/软件工程_software_engineering/01_复习资料/软件工程_期末复习工作台.html)（HTML 需与同目录的 `工作台资源/` 一起使用），或直接打印同目录下的复习讲义 PDF。

<h2 align="center" style="color:lightgreen" id="03">03 仓库结构</h2>

顶层目录用 `数字_中文_英文` 排序；课程及其内部目录使用 `中文_英文`。

| 顶层目录 | 内容 |
| --- | --- |
| [`0_通用_general/`](0_通用_general/) | 跨课程通用资料（整理中，见 [README](0_通用_general/README.md)） |
| [`1_大一_grade1/`](1_大一_grade1/) | 大一课程资料（整理中，见 [README](1_大一_grade1/README.md)） |
| [`2_大二_grade2/`](2_大二_grade2/) | 大二课程资料：目前资料主要集中在这里（见 [README](2_大二_grade2/README.md)） |
| [`3_大三_grade3/`](3_大三_grade3/) | 大三课程资料（整理中，见 [README](3_大三_grade3/README.md)） |
| [`4_其它_else/`](4_其它_else/) | 课程以外的资料：[`辩论_debate/`](4_其它_else/辩论_debate/)（整理中） |

### 2_大二_grade2（大二）

| 课程 | 主要内容 | 目录 |
| --- | --- | --- |
| 概率论与数理统计 | 按课次讲义、章节课件、期中要点、补充作业 | [概率论与数理统计_probability](2_大二_grade2/概率论与数理统计_probability/) |
| 计算机组成原理 | 第 1–6 章课件、计算机基础、学习辅助与真题 | [计算机组成原理_computer_organization](2_大二_grade2/计算机组成原理_computer_organization/) |
| 编译原理 | 教材、课件、复习与习题答案；词法分析、递归下降、LR 语法分析、代码生成、三地址码优化五个实验的代码、报告与验证；工具与归档 | [编译原理_compilers](2_大二_grade2/编译原理_compilers/) |
| 图形与动画 | 课件、复习题与答案、公式卡与考前资料 | [图形与动画_computer_graphics](2_大二_grade2/图形与动画_computer_graphics/) |
| 软件工程 | 按 8 章整理的课件、带 PPT 出处的期末复习工作台 / 讲义 / 速记 / 模拟卷、作业项目与参考书 | [软件工程_software_engineering](2_大二_grade2/软件工程_software_engineering/) |

<h2 align="center" style="color:lightgreen" id="04">04 参与贡献</h2>

发现错误、链接失效、内容过时，或者想补充新的课程资料，都非常欢迎：

- 直接提 [Issue](https://github.com/ScholarWuKong/ScholarWuKong-In-UESTC/issues) 指出问题或提供资料；
- 通过 Pull Request 提交修改或新增内容。

提交前请先读 [CONTRIBUTING.md](CONTRIBUTING.md)：里面有目录约定、文件体积限制、隐私与版权注意事项，以及一次好的 commit / PR 应该包含什么。

<h2 align="center" style="color:lightgreen" id="05">05 其他</h2>

- 问题与建议：<https://github.com/ScholarWuKong/ScholarWuKong-In-UESTC/issues>
- 个人主页：<https://scholarwukong.com/>
- 个人网站源码：<https://github.com/ScholarWuKong/ScholarWuKong.github.io>
- 感谢所有分享资料、提供建议和帮助纠错的同学；也感谢 [Fux-i/Learning-In-UESTC](https://github.com/Fux-i/Learning-In-UESTC) 与 [浙江大学课程攻略共享计划](https://github.com/QSCTech/zju-icicles) 提供的整理思路。

> 最近一次较大整理：2026-12-19。仓库中的日期为历史记录，具体课程要求请以你所在学期的任课教师和课程平台为准。
