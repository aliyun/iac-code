# 创建 RocketMQ 5.x 实例

## 何时采用

- 实例生命周期应由当前 ROS 栈管理，或既有实例的系列、规格、网络、可用性与成本无法满足要求时，使用 `ALIYUN::ROCKETMQ5::Instance` 新建实例。
- 需要同栈创建网络资源时，先创建 VPC 与交换机，再把输出 ID 传给实例；也可以复用既有网络 ID。实例资源接收 ID，不接收完整网络对象。
- 只需要复用已有实例时，不使用本资源创建副本；改用[查询已有 RocketMQ 5.x 实例](knowledge://clouds/aliyun/products/rocketmq/query-instance.md)或由调用方传入实例 ID。
- 需要 Serverless、公网访问或包年包月时，先确认目标地域的售卖组合、规格与计费方式，再写入属性。

## 选型与依赖

`ALIYUN::ROCKETMQ5::Instance` 的必填 `Properties` 为 `InternetInfo`、`ProductInfo`、`SeriesCode`、`SubSeriesCode`、`VpcInfo`。以下仅保留会改变设计、配置或排查结论的条件；其他嵌套字段以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rocketmq5-instance#concept-8fc6fdb)和 ROS schema 为准。

- **系列与子系列**：`SeriesCode` 常见示例包括 `standard`、`professional`、`ultimate`、`dedicated`、`shared`；`SubSeriesCode` 常见示例包括 `single_node`、`cluster_ha`、`serverless`。二者必须成组决策，官方资源定义中 `ultimate` 搭配 `cluster_ha`；完整可售组合仍随地域与售卖模式变化。Serverless 与非 Serverless 不能互转；非 Serverless 主系列仅支持从标准版到专业版再到铂金版（`ultimate`）的单向升级，不支持降级；子系列创建后不支持变更。官方规格页标注单节点版不再售卖，历史资源代码是否仍可见以实际售卖页与资源 schema 为准。
- **消息规格**：`ProductInfo.MsgProcessSpec` 是消息收发计算规格，实际可用值随地域与系列变化，不能把某个地域的示例当作全局枚举。官方规格页标注标准版实例以及专业版单节点实例不支持突发弹性，这类实例应按业务峰值提前规划容量。
- **私网依赖**：`VpcInfo.VpcId` 指定 VPC，交换机通过 `VSwitchId` 或 `VSwitchIds` 指定；`SecurityGroupId` 等字段是否必填取决于售卖模式与资源 schema，不要从 API 或 SDK 参数推断 ROS 层级。VPC 与交换机在实例创建后不支持普通变更，规划错误通常需要释放重建。
- **公网接入**：`InternetInfo.InternetSpec` 常见取值为 `enable`、`disable`。开启公网前先确认客户端出口、白名单与计费方式；固定带宽计费才需要设置 `FlowOutBandwidth`，并同步核对 `FlowOutType`。

## 容量、公网与计费

- 公网访问只收取下行带宽费用，上行流量不收费但受创建时固定带宽限制；计费口径见[公网访问费用](https://help.aliyun.com/zh/apsaramq-for-rocketmq/cloud-message-queue-rocketmq-5-x-series/product-overview/internet-access-fee)。`FlowOutType` 常见示例为 `paybytraffic`、`paybybandwidth`；固定带宽的 `FlowOutBandwidth` 常见范围为 1–1000 Mb/s，完整约束以资源 schema 为准。
- `InternetInfo.IpWhitelist` 仅作用于公网接入点，VPC 接入点暂不支持该白名单。未配置时默认允许公网 IP 访问；配置后仅允许白名单内 IP 访问。收紧访问来源时应显式配置并核对客户端出口。
- `ProductInfo.AutoScaling` 控制规格外突发弹性：超出基础规格的 TPS 会产生额外费用，超过弹性上限后仍会被限流，不能把弹性当作无限容量。容量与费用规则见[实例规格与选型](https://help.aliyun.com/zh/apsaramq-for-rocketmq/cloud-message-queue-rocketmq-5-x-series/product-overview/instance-specifications)。
- `MessageRetentionTime` 按小时计，实际范围与资源配额以官方资源定义和配额说明为准；5.x 消息存储按实际存储用量计费，保留时长越长存储成本越高。涉及发送/接收比例等容量参数时，先核对资源 schema 中的完整约束。
- `PaymentType` 常见示例为 `PayAsYouGo`、`Subscription`，完整取值与别名以资源 schema 为准。`Period` 与 `PeriodUnit` 搭配表示购买时长；`AutoRenew` 仅在 `PaymentType=Subscription` 时生效；`AutoRenewPeriod` 仅在开启自动续费后有效，单位为月，常见取值为 1、2、3、6、12。
- `InstanceName` 可选，长度为 3–64 个字符，不填写时以实例 ID 作为名称；`ResourceGroupId` 用于资源组归属，`Remark` 用于备注。

## 变更与易错边界

- 公网访问、实例规格、实例名称与备注可随资源更新调整；系列、子系列与 VPC 网络规划不能当作普通参数更新。需要跨过这些边界时先确认官方变更能力，必要时释放重建。
- `InternetInfo`、`ProductInfo`、`VpcInfo` 是 `Properties` 下的对象，子字段不能提升到 `Properties` 顶层；未展开的对象结构不要从 API 或 SDK 返回参数推断。
- 实例创建后可从实例资源输出获取实例 ID 与公网、VPC 接入点；需要状态、配额、网络等查询字段时使用数据源，完整输出边界见[查询专题](knowledge://clouds/aliyun/products/rocketmq/query-instance.md)。
- 系列不可逆、VPC 不可变更和公网/弹性费用会共同决定是否释放重建；不要只按单价比较，而忽略迁移和数据保留成本。

## 官方资料

- [产品概述：什么是云消息队列RocketMQ版](https://help.aliyun.com/zh/apsaramq-for-rocketmq/product-overview/what-is-apsaramq-for-rocketmq)
- [实例规格与选型](https://help.aliyun.com/zh/apsaramq-for-rocketmq/cloud-message-queue-rocketmq-5-x-series/product-overview/instance-specifications)
- [公网访问费用](https://help.aliyun.com/zh/apsaramq-for-rocketmq/cloud-message-queue-rocketmq-5-x-series/product-overview/internet-access-fee)
- [ALIYUN::ROCKETMQ5::Instance 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rocketmq5-instance#concept-8fc6fdb)
