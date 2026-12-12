# 新建包年包月实例选型与下单核对

适用于用 `ALIYUN::AMQP::Instance` 新建包年包月实例的场景：按专业版/企业版/铂金版联动确定存储、队列上限、TPS 及公网与消息轨迹配置。资源关系、依赖与输出引用见主入口[消息队列RabbitMQ版（AMQP）ROS 资源参考](knowledge://clouds/aliyun/products/amqp/amqp.md)；复用已有实例时不需要本页的购买决策，直接在 vhost/队列中引用既有 `InstanceId`。

依据：[ALIYUN::AMQP::Instance 官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-amqp-instance#concept-0d28864)（正文属性表，含逐属性“允许更新”标注）与 ROS `GetResourceType` schema 摘要；两者不一致处已标注，下单前以目标资源实时定义为准。

## 前提：计费与系列

- 产品不支持新购按量付费实例，新购 `PayType` 使用 `Subscription`。schema AllowedValues 还接受 `PrePaid`、`Prepaid` 等订阅别名及 `PayAsYouGo`/`PostPaid`/`PayOnDemand` 等多种后付费别名；枚举接受不代表产品支持新购后付费。
- 订阅实例必填 `InstanceType`：`professional`（专业版）、`enterprise`（企业版）、`vip`（铂金版）。
- `Period` 预付周期取值 1、2、3、6、12、24、36（月）；`OrderNum` 购买数量范围 1~9999。
- `PeriodUnit` 取值 `Month`/`Year`（schema 亦接受小写 `month`/`year`），默认 `Month`。帮助页描述为“自动续费周期”，schema 描述为订阅时长单位，涉及续费口径时核对官方定义。

## 存储（StorageSize）：随系列联动

- 官方正文：专业版与企业版固定为 200 GB，存储不是这两档的决策变量；铂金版为 m×100 GB，m 取 7~28（即 700~2800 GB、步长 100），按消息体量以 100 GB 为最小增量选择。
- schema 摘要另述该属性在 `InstanceType` 为 `vip` 时生效、专业版/企业版取值 0、整体 Range 0–2800，与帮助页“固定 200”表述不一致；两种口径不要混作同一条校验规则，创建前用 `GetResourceType` 核对目标系列实际约束。
- 允许更新，容量可后续调整。

## 队列上限（QueueCapacity）与自动上调

- 官方正文：取值范围 50~6000，要求 50 的整数倍；创建时非整数倍自动上调，如填 60 实际按 100 创建。实际创建与计费档位可能高于模板填写值，预算按上调后档位估算；建议直接填 50 的整数倍，避免“填 60 得 100”式的被动升配。
- schema 摘要按系列分档：专业版为 50–1000、步长 5，整体 Range 50–80000；企业版/铂金版的分档描述在摘录中被截断，取值未确认。该口径与帮助页统一区间/步长不一致；先确定实例系列，再用 `GetResourceType` 核对该系列可购档位，不要把 50~6000 当作所有系列的完整范围，也不据截断摘录推断企业版/铂金版档位。
- 允许更新；回读创建结果时确认实际容量。

## 私网 TPS（MaxTps）

- 离散档位且与 `InstanceType` 联动。专业版档位：1000、1500、2000、2500、3000、4000、5000；schema AllowedValues 全集（次/秒）：1000、1500、2000、2500、3000、4000、5000、8000、10000、15000、20000、25000、30000、40000、50000、100000、200000、300000、500000、800000、1000000。这只是完整定义入口，不是任一系列的可购白名单；企业版/铂金版档位的文字说明在摘录中被截断，指定档位前核对目标系列的官方定义与可购规格。
- 允许更新，可先选小档位后扩。

## 公网配套（SupportEip + MaxEipTps）

- `SupportEip`：`true`/`false`（schema 类型标注 string、AllowedValues 为布尔字面量，按 schema 原样传值）。
- `MaxEipTps` 仅在 `SupportEip` 为 `true` 时生效。官方正文：公网 TPS 取值范围 128~45000，要求 128 的整数倍，非整数倍创建时自动上调，如填 130 实际按 256 创建；schema 记录最小值 128、步长 128。
- 两项必须一并核对：只填峰值不开开关不生效；不需要公网时开关设 `false`，也不写 `MaxEipTps`；开启时按上调后的峰值估算费用。公网接入点用输出 `PublicEndpoint`，私网用 `PrivateEndpoint`/`ClassicEndpoint`。
- 两者均允许更新，可先按当前需求配置、后续再调整。

## 消息轨迹配套（SupportTracing + TracingStorageTime）

- `SupportTracing`：`true`/`false`（类型标注同上）；开启时 `TracingStorageTime` 条件必填，按排障回溯窗口与费用选择保留时长；不开启则不写保留时长。
- 帮助页保留时长取值为 3、5、7 天；schema 摘要枚举为 0、3、7、15（描述将 3/7/15 天列为已开启轨迹的保留时长）。两组取值不一致且摘录有截断，启用前（尤其铂金版）用 `GetResourceType` 与目标系列官方文档核对实际枚举与是否有强制开启要求，不把任一组当作完整枚举，也不推断摘录未给出的系列级强制条件。
- 两者均允许更新。

## 创建后的可更新边界

官方正文逐属性标注“允许更新”：

- 创建后不可改：`InstanceType`（系列）、`PayType`（付费类型）、`OrderNum`（购买数量）、`Period`（预付周期）、`PeriodUnit`（周期单位）。系列或预付周期选错只能新建实例并迁移业务，下单前必须与业务方确认。
- 允许更新：`InstanceName`（最长 64 字符）、`MaxTps`、`QueueCapacity`、`StorageSize`、`SupportEip`、`MaxEipTps`、`SupportTracing`、`TracingStorageTime`，仍受系列档位约束。容量与开关类配置可随业务增长调整，不必为未来峰值一次性买满。

## 下单前核对清单

1. `PayType` 为订阅类取值，订阅实例已填 `InstanceType`；`Period`/`PeriodUnit`/`OrderNum` 与预算一致。
2. 存储与系列匹配：专业版/企业版按官方正文固定 200 GB；铂金版 7~28 的整数×100 GB。
3. `QueueCapacity` 直接填 50 的整数倍并预估自动上调后的档位与费用；`MaxTps` 在目标系列允许的档位内。
4. 需要公网才开 `SupportEip`，并配套 `MaxEipTps` 按 128 的整数倍填写、预估上调；不需要则两项都不启用。
5. 需要轨迹才开 `SupportTracing`，同时确定 `TracingStorageTime`（帮助页 3/5/7 天；与 schema 枚举不一致处先核实）。
6. `InstanceType`、`PayType`、`OrderNum`、`Period`、`PeriodUnit` 创建后不可改，一次定对；容量、TPS、公网、轨迹类配置可留待后续更新。

## 易错边界与资料差异

- `GetResourceType` schema 摘要与帮助页正文在队列上限（范围/步长）、存储（专业/企业取值）、轨迹保留枚举、`PeriodUnit` 语义上不一致，且部分摘要有截断。本页联动结论依据官方 Instance 文档正文；两组口径不能混用，下单或启用前用 `GetResourceType` 实时核对目标资源定义，并以官方文档与控制台可购规格确认，不据截断摘录推断缺失细节。

## 官方来源

- ALIYUN::AMQP::Instance 资源文档（正文属性表，含逐属性“允许更新”标注）：https://help.aliyun.com/zh/ros/developer-reference/aliyun-amqp-instance#concept-0d28864
- 属性类型与校验范围：ROS `GetResourceType`（ResourceType 为 `ALIYUN::AMQP::Instance`）。
