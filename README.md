# 宏观与科技简报

双击 public/index.html 可离线查看已收录的各期，按期切换、按领域或主题筛选、复制或下载本期 Markdown。样刊采用历史报告，材料日期在来源旁。网页、assets 和 notes 三个目录要放在一起。

## 页面功能

- **领域与主题**：每篇标一个领域（财经或科技）和一个主题。顶部「全部 / 财经 / 科技」切换领域，右侧下拉框按主题细分，两者叠加生效。期号右侧会显示当期的领域构成。
- **概念注解**：正文里的概念标签，鼠标悬停显示简释，点击打开右侧抽屉，可以看到完整释义、相关概念，以及这个词出现在哪几期。顶栏「概念库」进入 concepts.html，支持按术语、英文名或释义关键词搜索。
- **更新一期**：顶栏右上角按钮，直接触发 GitHub Actions 的 generate 流程，跑完自动刷新页面。因为是静态站点，需要一次性地在弹窗里贴一个细粒度令牌（只勾该仓库的 Actions 读写），令牌只存在本机 localStorage，不上传。
- **不感兴趣**：每篇文章右侧栏可以标记，标记过的素材链接会随下一次更新提交给生成器，抓取时直接跳过。标记同样只存在本机。
- **关键数字与联想**：每篇给出该素材里的关键数字、背景脉络、相关联想和后续观察点，避免只给结论。
- **其他值得一瞥**：正文四篇之外，页面底部列出同批素材里另外几条值得一提的条目，带原链接。按领域或主题筛选时会自动隐藏。

## 数据结构

`issues/*.json` 的每张卡包含：`domain`（财经或科技）、`topic`（受控词表，见 build.py 的 TOPICS）、`hook`（一句话引子）、`fact`、`digits`（关键数字，2 到 4 组，value 必须含数字）、`context`（背景脉络）、`concepts`（两个概念，可写 `{zh, en, def}` 或 `{zh, en}`）、`mechanism`、`impact`、`chain`、`related`（相关联想）、`watch`（后续观察）、`question`、`source`。

每期 JSON 还可以有一个可选的 `also` 数组，写正文之外值得一提的条目：`{title, line, source}`，页面渲染成页面底部的「其他值得一瞥」。`hook` 与 `also` 都是可选的，旧期没有这两项也能正常构建。

`glossary.json` 是概念库。手工维护的条目带 `en`、`def`、`related`；`def` 留空时构建阶段会从词条里补齐，模型新产出的概念与释义会自动写回这个文件，构建时一并提交。


## 本地更新

在本目录运行 `python3 build.py` 即可从 issues 中的 JSON 重新生成 public。Python 3.9 或更新版本即可，无需安装第三方包。

配置环境变量 GEMINI_API_KEY 和 GEMINI_MODEL 后，可运行 `python3 generate.py`。脚本读取最近七天的 RSS 条目，每期优先生成四篇不同事件的分析。可核实的素材不足时允许少发，并在运行日志中标明篇数。脚本会核对来源编号与摘录，通过后写入上海时间当天的期刊。同日重新生成会更新同一期。对公开材料中的数字、推断应回看原文核实。

生成器支持两家模型后端，配置哪家的密钥就用哪家，代码不用改。两家都配时默认用 DeepSeek，可以用 `BRIEF_PROVIDER=gemini` 强制切换。

- DeepSeek：`DEEPSEEK_API_KEY`，`DEEPSEEK_MODEL` 可留空，默认 `deepseek-chat`。
- Gemini：`GEMINI_API_KEY`，`GEMINI_MODEL` 建议填 `gemini-3.8-flash`。

模型代际更迭较快。`gemini-2.5` 系列已对新建账户停用，调用会返回 404。Gemini 后端内置 3.8、3.7、3.5 flash 的降级链，遇到 429 或 503 限流、或模型已下线时自动换下一个，全部不可用才报错退出。DeepSeek 后端在模型名不可用时会提示检查 `DEEPSEEK_MODEL` 与账户余额。

不带密钥也可以先检查信源是否通畅：`python3 generate.py --dry-run` 只抓取并打印每个来源的条数，不调用模型、不写文件。信源共十五路：财经线是美联储、CNBC 财经、CNBC 经济、BBC 商业、界面新闻、NPR 商业；科学与科技线是 BBC 科学、Guardian 科学、ScienceDaily、Space.com、STAT 医药、Wired、TechCrunch、Electrek；中文生活线是 IT之家。单路失败只影响该路，返回内容不是 RSS 或连接超时会被跳过并在日志中标明。美联储站点在国内网络可能连不上，工作流跑在境外节点时正常。抓完会再做一次「跨源刷屏」过滤：某个专名出现在三个以上信源的标题里，说明当天议程被它垄断，相关素材最多留两条。

选题规则由提示词和 `assemble()` 共同保证。入口是「普通人会不会点开」三问：会不会动到读者的钱、身体、工作、房子、手机、饭桌、出行；有没有反常识；能不能一句话讲给不炒股不搞科研的朋友。公司内斗、融资轮次、财报股价、模型跑分、听证会与政策措辞默认只进 `also`。四篇按模型的推荐顺序取，只约束同一主题不重复、同一领域不超过两篇，不再按领域配额凑数，也不要求财经与科技各占几篇；同一来源最多两篇，`AI 与算力` 整期限一篇。素材不足以支撑四条不同主题时宁可少发，日志里会写明篇数。

密钥只放在本机环境变量或仓库 Secret 中，不要写进文件。若只想试跑一天的样刊，建议复制一份工程再运行，避免覆盖已有期刊。

## 启用 GitHub Pages

决定公开后，把本目录的内容作为独立 GitHub 仓库的根目录，包含隐藏的 .github 文件夹。Settings → Pages 的发布来源选 GitHub Actions。工作流需有权向默认分支提交生成的期刊。

在 Settings → Secrets and variables → Actions 中设置以下值。

- Secret `DEEPSEEK_API_KEY` 或 secret `GEMINI_API_KEY`，至少配一个。
- Variable `DEEPSEEK_MODEL`、`GEMINI_MODEL` 填写可用模型 ID，留空则用默认值。
- Variable `BRIEF_PROVIDER` 填 `deepseek` 或 `gemini`，留空则按已配密钥自动选择。
- Variable `BRIEF_START_DATE` 填写十周周期起始日，格式 YYYY-MM-DD。留空时停用定时生成。

Actions 中的 Macro & Tech Brief 可手动运行。publish-existing 发布现有样刊，无需密钥；generate 生成当天的新一期并发布。定时生成设在每周一、四北京时间 20:00，实际运行时间受 GitHub 排队影响。十周后跳过定时生成和部署，历史网页仍可阅读。抓取、模型调用或校验失败会中止本次工作流，线上继续展示上次成功部署的版本。

点击页面上的「更新一期」也需要一个令牌，和上面配的 Secret 是两回事：Secret 给 Actions 里的生成脚本用，页面按钮用的是你自己浏览器的细粒度令牌，需要勾该仓库的 Actions 读写权限，仅用于触发与查询运行状态。两者互不影响，也不需要互相替换。

