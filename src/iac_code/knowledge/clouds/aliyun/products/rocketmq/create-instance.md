# 创建 RocketMQ 5.x 实例

产品入口与核心选择见[消息队列RocketMQ版（RocketMQ 5.x）产品入口](knowledge://clouds/aliyun/products/rocketmq/rocketmq.md)。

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
- `PaymentType` 常见示例为 `PayAsYouGo`、`Subscription`，完整取值与别名以资源 schema 为准。`Period` 与 `PeriodUnit` 搭配表示购买时长；`AutoRenew` 仅在 `PaymentType=Subscription` 时生效；`AutoRenewPeriod` 仅在开启自动续费后有效，单位为月，常见取值为 1、2、3、6、12。付费类型与上述时长、续费属性创建后不能通过栈更新调整，应在创建前定案。`Period` 的文档说明（按月 1–6、按年 1–3）与资源 schema 摘要给出的取值集合不完全一致，写入前以资源 schema 与售卖页校验为准，不要据摘录推断完整枚举。
- `InstanceName` 可选，长度为 3–64 个字符，不填写时以实例 ID 作为名称；`ResourceGroupId` 用于资源组归属，`Remark` 用于备注。

## 输入类型与参数映射

- **属性类型决定参数类型**：`InternetInfo`、`ProductInfo`、`VpcInfo` 在资源定义中是 Map，用 Json 参数承载完整对象并以 `Ref` 整体绑定，不要拆成多个字符串参数或把子字段提升到 `Properties` 顶层；`SeriesCode`、`SubSeriesCode`、`PaymentType`、`InstanceName`、`Remark` 是 String；`Period`、`AutoRenewPeriod` 是 Integer，用 Number 参数；`AutoRenew` 是 Boolean。类型以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rocketmq5-instance#concept-8fc6fdb)为准，不从 API/SDK 参数反推。
- **换绑输入即属性完整值**：调用方声明改用某个已声明的 Json 参数提供某 Map 属性的值时，该参数承载的就是该属性的完整对象，把目标属性的引用整体改为 `Ref` 该参数即可。不要因为参数名是通用的交接/输入名称，就推断它是聚合多个属性的包裹对象，再用 `Fn::Select`、`Fn::Jq` 按属性名抽取同名子键：这会改变实际写入的属性值，属于超出调用方要求的改写。只有调用方明确说明该输入内部包含多个属性字段并指定要取其中某个字段时，才按键选取。调用方要求保留原参数时，仅指保留原参数的声明（可以不再被引用），不改变上述绑定方式，也不要求继续引用旧参数。
- **取值限制与枚举分开**：业务或调用方限定的取值写在参数 `AllowedValues`；本页给出的系列、子系列、计费与带宽取值是常见示例，不是产品完整枚举，完整集合查资源定义与售卖页。
- **可选属性也要按方案显式声明**：`PaymentType` 等可选属性创建后不可更新，业务已定案计费方式时显式写入，避免省略后与实例现状形成漂移，后续只能按[配置迁移与既有实例保护](knowledge://clouds/aliyun/products/rocketmq/migrate-instance.md)处理。

## 变更与易错边界

- 公网信息（`InternetInfo`）、消息规格（`ProductInfo`）、实例名称与备注可原地更新；系列、子系列、VPC、付费类型与时长续费不能靠栈内改参数更新，直接修改可能触发替换。逐项变更判定、并行迁移与既有实例保护见[配置迁移与既有实例保护](knowledge://clouds/aliyun/products/rocketmq/migrate-instance.md)。
- `Fn::GetAtt` 只能获取模板 `Resources` 中声明资源的已声明输出，不能作用于模板参数，也不能取参数的子字段，见[Fn::GetAtt 函数](https://help.aliyun.com/zh/ros/user-guide/function-getatt)。`Fn::GetAtt` 的第一个操作数是模板 `Resources` 中声明的资源逻辑 ID：`ALIYUN::ROCKETMQ5::Instance` 里的 `Instance` 只是资源类型短名，不是模板内的默认逻辑 ID。逻辑 ID 以调用方明确给出的名称为准，参数命名与输出引用都基于该逻辑 ID；误把类型短名当逻辑 ID，会连带参数名和下游 `Fn::GetAtt` 引用一起错位。切换输入来源时按调用方的明确绑定只改目标属性的引用，保留原有参数与下游引用，不要把参数误当资源输出、误用另一资源的输入。参数名与属性名是两套独立命名：调用方对某属性给出取值限制或要求额外传入该属性，属于属性级要求，不等于指定了参数名；参数命名逐项以调用方明确给出的名称为准，未明确给出的沿用调用方声明的命名约定，不要自行改用属性原名充当参数名或换绑其他参数。
- **必填输入与参数字段**：ROS 中“必填参数”由**不设置 `Default`** 表达——创建资源栈时未传值且无默认值会直接报错；参数定义里的 `Required` 字段只是控制台表单的必填显示提示，不参与参数校验，不能替代“无默认值”这一约束。`Required`、`Label`、`Description` 等属于表单展示信息；调用方只要求类型、取值限制、`NoEcho` 等必要字段时不要额外附加，避免引入调用方未要求的参数定义。需要输入值不回显时对相应参数设置 `NoEcho`。字段语义见[Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)。
- 实例资源可用的 `Fn::GetAtt` 输出为 `InstanceId`、`InstanceName`、`InternetEndpoint`、`VpcEndpoint`；客户端接入点只能取自实例资源。需要实例 ID 或接入点时按属性名用 `Fn::GetAtt` 取这些声明输出，不要用资源级 `Ref`、模板参数或数据源输出替代实例资源的属性级返回。需要状态、配额、网络等查询字段时使用数据源，完整输出边界见[查询专题](knowledge://clouds/aliyun/products/rocketmq/query-instance.md)。
- **条件启用创建**：用资源的 `Condition` 字段控制实例是否随栈创建时，引用该实例输出的栈输出应关联同一条件（[官方 Conditions 文档](https://help.aliyun.com/zh/ros/user-guide/conditions)的示例即对条件资源与其输出使用相同 `Condition`），避免实例被跳过后输出仍解析 `Fn::GetAtt` 引用；调用方已定义条件时复用既有条件，不要另造语义重复的条件。把已创建实例的条件从成立改为不成立可能按删除处理，先按[配置迁移与既有实例保护](knowledge://clouds/aliyun/products/rocketmq/migrate-instance.md)评估删除策略与引用一致性。
- 系列不可逆、VPC 不可变更和公网/弹性费用会共同决定是否释放重建；不要只按单价比较，而忽略迁移和数据保留成本。

## 官方资料

- [产品概述：什么是云消息队列RocketMQ版](https://help.aliyun.com/zh/apsaramq-for-rocketmq/product-overview/what-is-apsaramq-for-rocketmq)
- [实例规格与选型](https://help.aliyun.com/zh/apsaramq-for-rocketmq/cloud-message-queue-rocketmq-5-x-series/product-overview/instance-specifications)
- [公网访问费用](https://help.aliyun.com/zh/apsaramq-for-rocketmq/cloud-message-queue-rocketmq-5-x-series/product-overview/internet-access-fee)
- [ALIYUN::ROCKETMQ5::Instance 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rocketmq5-instance#concept-8fc6fdb)
- [Fn::GetAtt 函数](https://help.aliyun.com/zh/ros/user-guide/function-getatt)
- [Parameters 参数语法（Default/Required/NoEcho）](https://help.aliyun.com/zh/ros/user-guide/overview-10)
- [条件（Conditions）](https://help.aliyun.com/zh/ros/user-guide/conditions)
