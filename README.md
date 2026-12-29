# 热点雷达 · 每日双报

[最新早报](https://wuhong-001.github.io/hot-news-radar/) · [历史双报](https://wuhong-001.github.io/hot-news-radar/archive.html) · [运行记录](https://github.com/WuHong-001/hot-news-radar/actions/workflows/crawler.yml)

GitHub Actions 计划每天北京时间 **08:00** 启动一次采集，生成两份中文简报。任务可能排队，网页在生成完成后更新。云端运行不需要个人电脑在线。

| 版次 | 取材时段（北京时间） | 归档文件 |
|---|---|---|
| 早报 | 当天 00:00 至实际采集时刻，含采集时的实时榜单 | 当天日期加 `-am.html` |
| 晚报回顾 | 前一天 18:00 至 23:59，仅保留能确认发布时间的文章 | 前一天日期加 `-pm.html` |

晚报用早上仍能读取的订阅回溯，不保证覆盖已从订阅中移除的文章。手动运行会按实际时间重新生成并替换同名版本，历史提交可查。不会向飞书发送消息。

## 对话版双报

每天用同批次的两份归档生成一份 `YYYY-MM-DD-digest.md`，日期为北京时间当天。文件在网站根目录，随下一期更新。Qwen 在 GitHub Actions 上筛选各类新闻并生成影响分析和重点跟踪，脚本保留原始链接并排版。两份归档时间不匹配时拒绝拼接。单独的阅读任务只下载当天成品，不需要再次浏览新闻或轮询。历史完整版仍在归档页查看。

手动选择「使用已有归档重建网页及最新双报」时，仅从现有归档制作页面和对话版，不会采集新闻或改写归档。

## 数据与分析

- 复用上游的 NewsNow、RSS 抓取、来源域名校验、标题规范化和译文检查。[原有来源](config/config.yaml) 与 [补充来源](brief/feeds.yml) 合并，按国内、国际、财经、黄金、加密货币、人工智能、跨境电商、商业趋势分类。
- URL 和规范化标题先去重，每类选取至多四条，兼顾近期消息、来源分散和中外文报道。相似的入选候选交给模型复核。网页提供原文、精选外语标题译文、每类首条的影响分析及来源可用性。热榜、自动翻译和推断可能有误，重要信息应核对原始链接。
- 使用 [Qwen2.5-7B-Instruct GGUF](https://huggingface.co/Qwen/Qwen2.5-7B-Instruct-GGUF) 和 [llama.cpp](https://github.com/ggml-org/llama.cpp) 在临时 Linux 机器上推理，仅监听回环地址。模型下载或推理失败时可继续发布带有提示的原文。模型不使用 Codex 或商业 API，推送已关闭，无需个人密钥。
- [reports 分支](https://github.com/WuHong-001/hot-news-radar/tree/reports/editions) 存放公开的精选 JSON 和去重标题快照（gzip），不存全文。网页从归档重建。源码分支保留原有 TrendRadar 程序、配置、AI 和归档工具，上游工作流仅作为示例保留，双报入口为 [crawler.yml](.github/workflows/crawler.yml)。

## 运行与费用

在 Actions 中选「热点雷达早晚报」即可手动运行。项目使用公开仓库标准运行器及 GitHub Pages。参考 [计费说明](https://docs.github.com/en/actions/concepts/billing-and-usage) 和 [GitHub Pages 说明](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages)。缓存的两份模型文件合计约 4.68 GB，缓存失效会重新下载。长期运行关注仓库、站点和缓存容量。[公开仓库连续 60 天无活动时，GitHub 可能停用定时工作流](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/disable-and-enable-workflows)。

使用 Python 3.12 安装 `brief/requirements.txt` 中固定并校验哈希的依赖后，可运行 `python -m unittest brief.test_brief` 检查时段、去重与输出转义。模型和推理引擎的 SHA-256 在 [infer.sh](brief/infer.sh) 中校验。GitHub 临时令牌只在归档写入步骤显式使用，Pages 独立部署。后续如接入其他服务，仅在 GitHub Actions Secrets 中配置密钥。

本项目基于 [LeilaoMi/hot-news-radar](https://github.com/LeilaoMi/hot-news-radar/tree/65c232144ef3d04898652ef43dc35e569e0c6040) 改编。参阅 [上游文档](README-upstream.md) 和 [GPL-3.0 许可证](LICENSE)。

