# 费用估算

相关选型：[产品指南](knowledge://clouds/aliyun/products/ecs/ecs.md)。

- 通过 `aliyun_api` 调用 [DescribePrice](https://help.aliyun.com/zh/ecs/developer-reference/api-ecs-2014-05-26-describeprice)（`ResourceType: instance`），按目标地域、规格、镜像和磁盘配置查价，计费方式与周期须与方案一致。
- 系统盘参数使用 `SystemDisk.*`；资源清单中的 ECS 费用须包含所配磁盘，或单列磁盘费用，避免漏算或重复计费。
- ESSD 系统盘（`SystemDisk.Category=cloud_essd`）省略 `SystemDisk.PerformanceLevel` 时默认 PL1。候选指定等级时必须显式传该等级，不能把省略等级的报价标成 PL0。
- 整机询价时逐盘传参。每块指定等级的 ESSD 数据盘都要在同一请求中传 `DataDisk.N.PerformanceLevel`（首块为 `DataDisk.1.PerformanceLevel`），只传系统盘等级不能代替。无数据盘时省略 `DataDisk.*`，不支持性能等级的盘不传等级。
- 资源清单按盘写明类型、容量和实际等级，采用默认值也要写全（如 ESSD 系统盘写“默认 PL1”）。逐个候选对照询价入参，配置变动须重新询价。费用明细与汇总取该候选的同一份成交报价，价格相同也不能混用。
- 合计采用本账号 **`TradePrice`（优惠后最终价）**，`OriginalPrice`（原价）单列参考；`DiscountPrice` 是减免金额，不是应付价。
- 按量用 `PriceUnit: Hour`、`Period: 1` 询价后按使用时长换算，月预算默认 720 小时并注明假设；包年包月才用 `Week/Month/Year` 及对应 `Period`。公网费用另计，未知费用待确认。

## 跨年限比较与折扣

回答 ECS 包年包月“几折”时标明比较基准。目录折扣和年均价比可以同时成立，不能用其中一个否定另一个。

- 目录折扣用同一报价、同一配置和期限的 `TradePrice ÷ OriginalPrice × 10` 表示几折。整机看整机合计，组件看对应明细。不能把某个组件的折扣或各组件折数的算术平均当成整机折扣。
- 年均价比用 `多年成交总价 ÷ 年数 ÷ 同配置一年成交价`。相对节省比例为 1 减去年均价比。先核对地域、数量、配置、币种与费用范围一致。
- 多个方案分别计算。用年均成交价乘年数还原各自总价，组件明细齐全时，再核对各组件的原价和成交价之和能否分别对上整机金额。
- 缺少同期限原价或分母无效时，目录折扣待确认，只报告有依据的比较。不借用其他规格原价，也不按短期成交价反推原价。仅凭年限或价差不能认定是新客或活动优惠。

## 包年包月的退出成本

比较长期预付方案时，说明资金占用，并分开判断降配和退订。购买年限和时长折扣不能证明订单禁止退款。

- 保留实例并降低规格时，先核对是否支持目标变配。符合条件的[降配退款](https://help.aliyun.com/zh/user-center/description-of-downgrade-refund-rules)按适用规则计算新旧配置差额，结果可能为零。
- 迁走业务不会自动退款。提前终止实例要核对[退订资格](https://help.aliyun.com/zh/ecs/refund-instructions/)。符合条件的在用实例可申请非全额退订，不能按剩余年数承诺退款。若订单命中的活动明确禁止退订，按该限制说明，降配资格另查。
- 未核实订单时保留条件，具体可退金额以相应订单页面试算为准。

## 计费转换与节省停机

符合条件的普通按量付费实例与包年包月实例可互转。抢占式实例与这两类实例不能原地互转，即使 GPU 服务器规格相同也一样。改用抢占式需评估中断风险，另购实例并迁移验证后再考虑释放原实例。[计费方式转换](https://help.aliyun.com/zh/ecs/instance-types/)

普通停机仍收算力费。ECS 按量付费实例和抢占式实例（含 GPU 服务器）均可主动节省停机。保留实例时仅成功进入节省停机模式才暂停算力计费，保留的云盘仍收费。
[节省停机](https://help.aliyun.com/zh/ecs/user-guide/economical-mode)要求专有网络、无本地盘且无持久内存，系统内关机不生效。比较间歇使用方案时，优点和费用假设要写清适用条件。主动节省停机无需释放实例，也无需等待抢占式中断回收。

## ECS 文件备份基础版免费额度

ECS 文件备份基础版激活并生成备份版本后，按实例挂载的块存储总容量抵扣。主账号与 RAM 用户跨地域共享 100 GiB 免费存储额度（“100GB 免费存储”），仅抵扣文件备份费，不抵扣系统盘租费或自动快照策略产生的快照费。
超出额度的容量按量计费。购机页的“激活备份”入口不能证明已开通或还有剩余额度，可在云备份控制台的全部地域视图核实。[免费额度说明](https://help.aliyun.com/zh/cloud-backup/product-overview/free-quota-description-for-ecs-file-backup-essential-edition)
