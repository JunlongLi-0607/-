# Chart Agent

用自然语言查询 UCI Online Retail 电商数据、生成交互图表，并核对实际指标、单位换算与数据来源。

[部署到 Render](https://render.com/deploy?repo=https://github.com/JunlongLi-0607/-)

## 功能

- 单 Agent 使用阿里云 OpenAI 兼容接口，自主查看数据字典、编写只读 SQL、调用图表工具。
- 销售金额、订单数、销量、客单价；按月、年或国家分组，支持日期及单个国家筛选。
- ECharts 折线、柱状及分类散点图，可调整样式、坐标范围、标签和缩放。
- 查询结果按确定性指标公式独立复算；折叠核对区展示口径、单位和来源，点击数据点更新换算示例。
- 仍为 Demo：单指标、单系列，不支持月×国家堆叠、预测、利润和净收入。

## 本地运行

需要 Python 3.10+，无额外 Python 依赖。

```powershell
python prepare_data.py
Copy-Item .env.example .env
# 在本地编辑 .env，填写接口密钥、Base URL 和模型名
python server.py
```

打开 http://127.0.0.1:8765/ 。首次下载并导入约54万条明细，需要数分钟；ECharts 使用 CDN，需要联网。

示例：“画出2011年1月至11月每月销售额趋势，用万英镑表示。”

## 公开部署

点击上方 Render 部署按钮，登录并选择本仓库的 Blueprint。使用 render.yaml 的免费实例配置，环境变量 DASHSCOPE_API_KEY 填你的密钥；BASE_URL 必须与密钥地域及工作空间一致，可改为百炼控制台提供的完整 OpenAI 兼容地址。MODEL 默认 qwen3.7-flash。

Docker 构建会从 UCI 下载数据并创建数据库。部署完成后使用 Render 实际分配的 HTTPS 地址分享。免费服务的休眠、额度和可用性以 Render 当前规则为准；GitHub 仓库地址本身不能运行 Python 后端，GitHub Pages 也不能代替后端。

密钥只放本地 .env 或托管平台环境变量，不提交 GitHub、不发送给浏览器。公开访问者无需登录；生成请求消耗部署者的模型额度。服务限制最多2个并行任务；每次模型调用最多8轮，SQL设有计算与行数上限。适合小范围 Demo，不具备正式生产的持久限流、账户或费用预算管理。

## 数据与口径

来源：[UCI Online Retail](https://archive.ics.uci.edu/dataset/352/online+retail)。Chen, D. (2015), DOI https://doi.org/10.24432/C5BW33 ，数据许可 CC BY 4.0。

原始数据541,909行，38个国家/地区，2010-12-01至2011-12-09。保留取消、负数量、零价格和缺失客户ID的原始记录。派生数据库及分析转换由本项目完成；金额以整数千分之一英镑存储。data/manifest.json 保存原文件哈希和来源。

默认正向销售口径：排除C开头取消单，数量>0且单价>0。销售额为数量×单价合计；订单数按订单号去重；销量为数量合计；客单价为同范围销售额÷订单数。不是扣除退货后的净收入，也不是利润；不做汇率转换。2011年12月不完整。派生指标由本项目定义，不冒充UCI官方指标。语义匹配仍为保守关键词规则，需要结合口径判断。

保留 population.json 和旧人口查询类用于回归测试，网页和当前 Agent 默认使用电商数据。

## 验证

准备数据后运行 `python -m unittest -v`，前端核对区测试 `node test-review.cjs`（需 Node.js）。
