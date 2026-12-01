# 宏观与科技简报

双击 public/index.html 可离线查看两期专题样刊，按期切换、筛选主题、复制或下载本期 Markdown。样刊采用历史报告，材料日期在来源旁。网页文件和 notes 文件夹应放在一起。

## 本地更新

在本目录运行 `python3 build.py` 即可从 issues 中的 JSON 重新生成 public。Python 3.9 或更新版本即可，无需安装第三方包。

配置环境变量 GEMINI_API_KEY 和 GEMINI_MODEL 后，可运行 `python3 generate.py`。脚本读取最近七天的 RSS 条目，每期优先生成四篇不同事件的分析。可核实的素材不足时允许少发，并在运行日志中标明篇数。脚本会核对来源编号与摘录，通过后写入上海时间当天的期刊。同日重新生成会更新同一期。对公开材料中的数字、推断应回看原文核实。

生成器支持两家模型后端，配置哪家的密钥就用哪家，代码不用改。两家都配时默认用 DeepSeek，可以用 `BRIEF_PROVIDER=gemini` 强制切换。

- DeepSeek：`DEEPSEEK_API_KEY`，`DEEPSEEK_MODEL` 可留空，默认 `deepseek-chat`。
- Gemini：`GEMINI_API_KEY`，`GEMINI_MODEL` 建议填 `gemini-3.8-flash`。

模型代际更迭较快。`gemini-2.5` 系列已对新建账户停用，调用会返回 404。Gemini 后端内置 3.8、3.7、3.5 flash 的降级链，遇到 429 或 503 限流、或模型已下线时自动换下一个，全部不可用才报错退出。DeepSeek 后端在模型名不可用时会提示检查 `DEEPSEEK_MODEL` 与账户余额。

不带密钥也可以先检查信源是否通畅：`python3 generate.py --dry-run` 只抓取并打印每个来源的条数，不调用模型、不写文件。信源共六路（美联储、CNBC 财经、FT、欧洲央行、TechCrunch、IT之家），单路失败只影响该路，返回内容不是 RSS 或连接超时会被跳过并在日志中标明。

密钥只放在本机环境变量或仓库 Secret 中，不要写进文件。若只想试跑一天的样刊，建议复制一份工程再运行，避免覆盖已有期刊。

## 启用 GitHub Pages

决定公开后，把本目录的内容作为独立 GitHub 仓库的根目录，包含隐藏的 .github 文件夹。Settings → Pages 的发布来源选 GitHub Actions。工作流需有权向默认分支提交生成的期刊。

在 Settings → Secrets and variables → Actions 中设置以下值。

- Secret `DEEPSEEK_API_KEY` 或 secret `GEMINI_API_KEY`，至少配一个。
- Variable `DEEPSEEK_MODEL`、`GEMINI_MODEL` 填写可用模型 ID，留空则用默认值。
- Variable `BRIEF_PROVIDER` 填 `deepseek` 或 `gemini`，留空则按已配密钥自动选择。
- Variable `BRIEF_START_DATE` 填写十周周期起始日，格式 YYYY-MM-DD。留空时停用定时生成。

Actions 中的 Macro & Tech Brief 可手动运行。publish-existing 发布现有样刊，无需密钥；generate 生成当天的新一期并发布。定时生成设在每周一、四北京时间 20:00，实际运行时间受 GitHub 排队影响。十周后跳过定时生成和部署，历史网页仍可阅读。抓取、模型调用或校验失败会中止本次工作流，线上继续展示上次成功部署的版本。
