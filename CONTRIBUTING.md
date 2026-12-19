# 如何参与贡献

欢迎补充资料、纠正错误，或者更新已经过时的内容。在动手之前，请先确认：

1. 已将本地仓库同步到最新的 `main` 分支，并在此基础上做修改：
   ```bash
   git clone https://github.com/ScholarWuKong/ScholarWuKong-In-UESTC.git
   cd ScholarWuKong-In-UESTC
   git pull --ff-only
   ```
2. 你想提交的资料是仓库中还没有的，或者已有但已经过时、需要更新的。
3. 你有权分享这份资料，或者已经获得原作者的许可；不要提交包含他人隐私或真实姓名、学号的内容。

## 贡献方式

### 1. 提 PR（推荐）

1. 将本仓库 fork 到自己的 GitHub 账号；
2. 把仓库 clone 到本地，新建一个分支（例如 `git switch -c add-some-notes`）；
3. 把资料放到对应目录，并按下面的约定更新相关 `README.md`；
4. 提交（commit）并 push 到自己的 fork，然后在 GitHub 上发起 Pull Request，等待维护者合并。

如果暂时不熟悉 Git，也可以先提 Issue 说明情况，维护者会协助整理。

### 2. 提 Issue

如果不方便发起 PR，可以通过 [Issues](https://github.com/ScholarWuKong/ScholarWuKong-In-UESTC/issues) 提交资料或建议：

- 在 Issue 里说明资料内容、来源、希望放进哪个课程目录；
- 资料较大时可以上传到网盘并在 Issue 中给出链接，或先联系维护者确认放置方式；
- 如果在 Issue 里提交了资料，请顺便写上你的 GitHub 用户名，方便在致谢或 Contributors 中注明来源。

## 目录与命名约定

- 顶层目录按 `数字_中文_英文` 排列，例如 `2_大二_grade2/`；
- 课程及其内部目录使用 `中文_英文`，例如 `编译原理_compilers/`、`学习资料_docs/`；
- 新资料放到对应的 `年级 → 课程 → 资料类型` 目录下，例如：
  - `学习资料_docs/`：教材、课件、复习资料、习题答案
  - `实验作业_labs/`：实验题目、提交代码、报告、验证
  - `工具链_tools/`：编译器、工具与工具说明
  - `原始归档_archives/`：原始压缩包
- 如果新增了课程或目录，请同时更新所在课程目录的 `README.md` 和上一级 `README.md` 的索引，确保链接有效；
- 改名或移动目录时，请同步更新所有引用它的 Markdown 链接。

## 提交前检查

- [ ] 资料放在正确的课程和目录下，并更新了相关 `README.md`；
- [ ] 不包含真实姓名、学号、手机号、邮箱等个人敏感信息（公开实验报告请使用匿名版）；
- [ ] 不包含 `.workbuddy/`、`_extract/`、`acl-recovery/`、`__pycache__/`、`*.pyc`、`*.tmp`、`*.log`、构建输出或其他临时文件；
- [ ] 没有无意间提交重复文件；同名资料尽量只保留一份；
- [ ] 控制文件体积：**单文件不超过 100 MB，超过 50 MB 建议先精简、压缩或换个存储方式**；大视频、大型数据集和安装包不建议直接放进 Git；
- [ ] 注明资料出处；不要提交不允许公开的教师课件、教材或试题；如原作者不希望公开，请联系删除；
- [ ] commit 粒度适中：一次提交说明一件事，不要把大量无关文件混在同一个 commit 里；commit message 简明说明改了什么；
- [ ] 如果改动的是编译原理实验代码，建议先运行对应的验证脚本，确认没有引入回归。

## 版权与隐私

- 本仓库仅用于课程学习交流，禁止商业使用；
- 资料版权归原作者或任课教师所有。提交前请确认你有权公开分享；
- 公开报告和代码中不要放入真实个人信息；个人提交副本保存在 `.gitignore` 已忽略的 `2_大二_grade2/编译原理_compilers/iCoding提交_*_private/` 目录（仅本机，不进入 Git、不随仓库公开）；个人笔记和其他隐私文件请放在仓库之外；
- 若发现某份资料不宜公开，或认为它侵犯了你的权益，请通过 Issues 联系维护者处理。

## 联系与讨论

- Issue：[ScholarWuKong/ScholarWuKong-In-UESTC Issues](https://github.com/ScholarWuKong/ScholarWuKong-In-UESTC/issues)
- 个人主页：<https://scholarwukong.com/>

感谢每一位愿意补充、纠错和分享的同学。
