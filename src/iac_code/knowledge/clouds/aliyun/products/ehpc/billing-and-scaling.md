# 计费、续费与计算弹性

本页覆盖 `ALIYUN::EHPC::Cluster` 的成本与算力弹性决策，字段完整定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ehpc-cluster#concept-2427604)。

## 何时采用

决定集群 ECS 实例付费方式、是否自动续费、是否使用抢占式计算节点或自动伸缩时阅读本页。节点规格与数量本身见[创建 E-HPC 集群](knowledge://clouds/aliyun/products/ehpc/create-cluster.md)。

## 付费方式与续费

- `EcsChargeType` 规范取值 `PostPaid`（按量付费）/`PrePaid`（包年包月）；schema AllowedValues 另接受 `PayAsYouGo`、`Subscription` 等大小写/别名写法（这些是常见示例，完整集合见官方 schema，不是校验白名单），生成模板优先用规范值。
- 选 `PrePaid` 须配套 `Period`（购买时长）与 `PeriodUnit`（时长单位）。`PeriodUnit` 描述文本写 `Year`/`Month`/`Hour`，但 schema AllowedValues 为 `Week`/`Month`/`Year`（默认 `Month`）：以 AllowedValues 为准，`Hour` 不在枚举内；`Period` 合法取值随 `PeriodUnit` 变化，完整组合在摘要中截断，查官方文档。
- 自动续费描述冲突：官方描述称选 `PrePaid` 时默认开启自动续费，而 `AutoRenew` 的 schema 默认值为 `false`。需要自动续费时显式设置 `AutoRenew` 为 `true`，不要依赖默认值。
- `AutoRenewPeriod`（integer）仅在 `AutoRenew` 为 `true` 时生效。

## 抢占式计算节点

- `ComputeSpotStrategy` AllowedValues：`NoSpot`（计算节点为按量付费实例）/`SpotWithPriceLimit`/`SpotAsPriceGo`；后两种竞价方式的完整说明在摘要中截断，见官方文档。
- `ComputeSpotPriceLimit` 为 string 而非 number，表示计算节点每小时最高价，最多 3 位小数，与抢占策略配合使用；生效条件在摘要中截断，查官方文档。

## 弹性与超线程

- `IsComputeEss`（boolean，默认 `false`）为计算节点自动伸缩开关。
- `ComputeEnableHt`（boolean）为计算节点超线程开关，完整语义在摘要中截断，见官方文档。

## 易错边界

- `Hour` 不在 `PeriodUnit` 的 AllowedValues 内；描述与 schema 冲突时以 schema 为准。
- 依赖“`PrePaid` 默认自动续费”的描述会与 `AutoRenew` 默认 `false` 冲突，需要续费保障时显式写入 `AutoRenew` 与 `AutoRenewPeriod`。
- 抢占价格上限是 string 类型，写成 number 或超过 3 位小数都不符合 schema。
