# 选择计费与部署形态

本页覆盖会改变 Milvus 实例费用、可用性或部署形态的属性取舍。字段级完整定义以[官方 ROS 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-milvus-instance)为准。

## 何时采用

- `PaymentType` 必填，可取 `PayAsYouGo`（按量付费）或 `Subscription`（订阅）。短期或弹性用量优先评估按量付费；长期稳定使用可评估订阅，但价格、优惠与商务条件以产品计费资料为准。
- 业务要求更高可用性或多可用区容灾时，评估 `Ha`、`MultiZoneMode`、`IsMultiAzStorage` 与 `LoadReplicas`；启用前先确认网络、可用区和服务端支持。
- 需要更多加载副本承载读负载时，评估 `LoadReplicas`；不要把字段名当作自动扩容策略，具体容量与副本关系以官方资源定义为准。

## 依赖什么

- 订阅相关属性：`PaymentDuration`（订阅时长）、`PaymentDurationUnit`（单位，可取 `Month`、`Year`）、`AutoPay`（订单是否自动支付）、`AutoRenew`（订阅是否自动续费）、`PromotionNo`（优惠编号）。
- 部署形态相关属性：`Ha`（是否启用高可用）、`MultiZoneMode`（多可用区部署模式，可取 `Single`、`Two`、`Two_ha`）、`IsMultiAzStorage`（是否启用多可用区存储）、`LoadReplicas`（加载副本数量）。
- 多可用区形态依赖网络规划：`VpcId`、`VSwitchIds`、`ZoneId` 与部署形态字段的组合约束未在官方摘要中给出，启用前结合网络设计查询官方资源定义。

## 容易踩的坑

- 这些字段除 `PaymentType` 外均为可选：只在用户明确要求、业务条件明确或官方 schema 标记为条件必填时写入，不主动补齐默认值。
- `PaymentDuration`、`PaymentDurationUnit`、`AutoPay`、`AutoRenew`、`PromotionNo` 语义上服务于订阅订单；是否在按量付费形态下被允许以官方 schema 为准，不要凭语义推断。
- 高可用、多可用区部署、多可用区存储与加载副本不是同一概念，官方摘要未给出组合规则，不能互相推断。
- 订阅时长范围、条件必填关系与订单/续费联动未在摘要中给出；写入具体值前查询官方资源定义，不把已见枚举当作完整约束。

## 官方来源

- `ALIYUN::Milvus::Instance` 计费、部署属性与枚举：https://help.aliyun.com/zh/ros/developer-reference/aliyun-milvus-instance
- 产品托管与部署能力背景：https://help.aliyun.com/zh/milvus/
