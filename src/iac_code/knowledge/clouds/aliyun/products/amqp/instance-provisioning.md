# 购买与配置实例（ALIYUN::AMQP::Instance）

本页说明通过 ROS 购买实例时的计费、系列、规格档位与可选能力开通条件。属性全集与校验范围以官方 schema 为准：[ALIYUN::AMQP::Instance](https://help.aliyun.com/zh/ros/developer-reference/aliyun-amqp-instance#concept-0d28864)。以下属性均直接位于资源 `Properties` 下；schema 标注可选，但存在条件必填与条件生效。

## 计费与系列

- `PayType`：产品不支持新购按量付费实例，新购应使用订阅取值 `PrePaid`/`Subscription`（schema 亦接受大小写等别名）。AllowedValues 虽列出多种后付费别名，枚举接受不代表产品支持新购后付费，别名全集见官方 schema。将付费类型参数化时，按[模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)编写 AssociationProperty、Label 与参数分组，付费类型参数常用 `AssociationProperty: ChargeType`。
- `Period` / `PeriodUnit`：订阅时长取值 1、2、3、6、12、24、36；单位 `Month`/`Year`（schema 亦接受小写 `month`、`year`），默认 `Month`。配合订阅计费使用；schema 摘要未标注 `Period` 的条件必填性，需要时核对官方 schema。
- `InstanceType`：订阅实例必填，取值 `professional`（专业版）、`enterprise`（企业版）、`vip`（铂金版），决定下方规格档位与轨迹能力。
- `InstanceName` 最长 64 字符；`OrderNum` 为一次创建实例数量，范围 1–9999。

## 规格档位（与 InstanceType 联动）

选档时按系列核对区间与步长，不能只看 schema 整体 Range：

- `MaxTps`：专业版合法档位 1000、1500、2000、2500、3000、4000、5000；企业版、铂金版另有更高档位（全量 AllowedValues 见官方 schema）。schema 中企业版档位的文字说明存在排版歧义，指定档位前核对目标实例系列与可购规格。
- `QueueCapacity`：schema 整体范围 50–80000；专业版 50–1000、步长 5，企业版 200–6000、步长 100，铂金版 200–80000、步长 100。帮助页给出的统一区间与步长和 schema 不同，选择档位时以目标实例系列的可购规格为准。
- `StorageSize`（存储，GB）：仅 `vip` 生效，铂金版可配置 700–2800、步长 100；专业版与企业版按 schema 描述自定义值为 0。帮助页另列专业版与企业版的固定存储容量，购买前核对。

## 公网访问与消息轨迹

- `SupportEip`：是否开启公网访问。schema 类型标注 string，AllowedValues 为布尔字面量 `true`/`false`，按 schema 原样传值。
- `MaxEipTps`：公网峰值 TPS，仅 `SupportEip` 为 `true` 时有效；最小 128，步长 128。
- `SupportTracing`：是否开启消息轨迹，类型标注同 `SupportEip`。
- `TracingStorageTime`：开启轨迹时必填。schema 枚举为 0、3、7、15，描述将 3、7、15 天列为已开启轨迹的保留时长。另有帮助页要求铂金版须开启轨迹并设为 15 天，与部分 schema 描述不一致，购买或启用前核对目标实例的实际能力。
- 公网、轨迹等可选能力仅在用户要求或满足启用条件时写入，配置取舍边界见[复用已有资源与同栈创建](knowledge://clouds/aliyun/products/amqp/resource-dependencies.md)。

## 易错点

- 官方摘要中的 `support_eip`、`instance_type` 等是 API 风格参数名，对应 ROS 属性 `SupportEip`、`InstanceType`；模板必须使用 ROS 属性名，不得凭 API/SDK 参数名推断 ROS 层级。
- 接入点输出按实际接入网络选用：未开启公网时不要依赖 `PublicEndpoint` 的可用性。返回属性全集与同栈依赖接线见[复用已有资源与同栈创建](knowledge://clouds/aliyun/products/amqp/resource-dependencies.md)。
