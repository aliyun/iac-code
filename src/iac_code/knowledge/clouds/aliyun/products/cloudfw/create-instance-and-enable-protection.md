# 创建实例并开启防护

[返回云防火墙产品入口](knowledge://clouds/aliyun/products/cloudfw/cloudfw.md)

本专题适用于用 `ALIYUN::CLOUDFW::Instance` 购买实例，或用 `ALIYUN::CLOUDFW::AllFwSwitch` 开启目标实例全部防火墙开关的场景。先完成计费、版本和容量选择，再处理资源依赖；开关资源不会补建实例或访问控制策略。

## 购买前确定计费与周期

依据 [ROS Instance 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudfw-instance)，`PayType` 必填。`PayAsYouGo`（按量付费）和 `Subscription`（包年包月）是常见语义示例，官方还列有兼容别名；不要把这两个示例当作完整枚举或参数白名单，调用方明确提供的合法取值应逐字保留。

- `PeriodUnit` 为 `Month` 时，`Period` 可取 `1`、`3`、`6`；为 `Year` 时可取 `1`、`2`、`3`。`PeriodUnit` 默认 `Month`，但不要因此给所有模板自动补写该属性。
- `AutoPay` 控制是否自动支付账单，`AutoRenew` 控制预付费实例是否自动续订；后者不是按量付费实例的续费开关。
- 需要控制台计费类型选择器时，可在对应参数定义内使用 `AssociationProperty: ChargeType`。它属于 `Parameters` 元数据，不能替代 `Properties.PayType`，也不是所有模板的必选项。

## 按版本和防护对象规划容量

`Spec` 的官方取值为 `PremiumVersion`、`EnterpriseVersion`、`UltimateVersion`。版本同时影响功能和容量，应结合[版本功能对比](https://help.aliyun.com/zh/cloud-firewall/cloudfirewall/functions-and-features)选择。以下仅列会改变选型或校验结论的条件，完整定义以资源页和目标 schema 为准。

### 互联网边界与访问控制

- `Bandwidth` 是公网处理能力，范围 `10`–`15000` Mbps；`IpNum` 是可防护公网 IP 数，通用范围 `20`–`4000`，`PremiumVersion` 为 `20`–`1000`。带宽和 IP 数应分别估算。
- `AclExtension` 用于默认访问控制授权不足时扩展全局规格，互联网与 VPC 边界 ACL 共享占用。当前在线资源页标注 `0`–`300000`，既有 ROS 属性摘要标注 `0`–`50000`；生成范围校验前须用目标环境 `GetResourceType` 复核，不能将任一数值当作跨版本固定限制。

### VPC 边界

- `VpcBandwidth` 是 VPC 网络处理能力，范围 `1000`–`15000` Mbps，不要与公网 `Bandwidth` 的下限混用；`VpcFirewallNum` 范围为 `2`–`500`。
- `PremiumVersion` 下会忽略 `VpcFirewallNum`，不能只检查通用范围就认定配置生效。
- 产品侧的 VPC 防火墙实例计数取决于组网：云企业网企业版按转发路由器 TR、基础版按 VPC、对等连接按 VPC 对计算。该口径用于容量评估，不应未经当前 schema 证实就直接等同于某个 ROS 数值字段；背景见[产品概述](https://help.aliyun.com/zh/cloud-firewall/cloudfirewall/)。

### NAT 边界

`NatBandwidth` 是 NAT 防火墙处理的私网访问互联网流量带宽，范围 `0`–`1000` Mbps；`NatFirewallNum` 范围为 `0`–`20`，每个 NAT 网关实例对应一个 NAT 防火墙实例。数量应基于实际 NAT 网关规划，版本默认配套见当前资源定义，不用默认值覆盖调用方明确配置。

### 日志与多账号

- 实例默认含 7 天免费日志存储与审计；需要更长留存或满足合规要求时，评估 `LogAnalysis` 并按需规划 `LogStorage`。后者范围为 `1000`–`500000` GB；“10M 公网带宽、留存 6 个月、1000GB”只是官方容量估算示例，不是固定配置。两者的条件关系以当前资源定义为准。
- `MultiAccountManagement` 用于企业多账号统一管理，`AccountNum` 表示成员账号数；当前资源页范围为 `1`–`1000`，其可见和生效条件按当前 schema 核对。关闭统一管理前，须先在控制台关闭所管理成员账号的防火墙资产保护并删除成员账号，修改模板字段不等于完成这些云端操作。

## 新建、复用与更新判断

`IgnoreExisting` 决定已有实例时的创建行为：`False` 让 ROS 执行唯一性检查，已有实例会导致创建报错；`True` 不执行唯一性检查，已有实例会跳过创建。它不是只读导入，也不代表当前栈获得既有实例的完整生命周期所有权。涉及非 ROS 创建实例的更新或删除时，先阅读当前资源定义，不假定栈删除会清理该实例。

当前官方属性表将上述购买属性及 `IgnoreExisting` 均标为不允许更新。变更计费、周期、版本或容量前，应核对目标 schema 和替换影响，不要套用“所有属性均可原地更新”的假设。

`Fn::GetAtt` 可读取 `InstanceId` 和 `OrderId`，分别用于实例引用和订单标识。实例没有 `GroupUuid` 输出；地址簿数据源与实例没有天然创建依赖。

## 开启全部开关的依赖与边界

依据 [ROS AllFwSwitch 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudfw-allfwswitch)，`InstanceId` 是可选 String 且不允许更新；资料未说明省略时如何选择目标，因此目标明确时必须提供真实实例 ID。更改目标前也应核对替换行为。

- **同栈创建**：将 `InstanceId` 写为 `{"Fn::GetAtt": ["<实例逻辑ID>", "InstanceId"]}`，使开关依赖已声明的 `Instance`。
- **复用已有实例**：使用真实字面 ID，或 `{"Ref": "<实例ID参数>"}`；实例必须在操作前已存在，栈内没有自动创建依赖。
- **输出限制**：官方未提供 `Fn::GetAtt` 输出。需要输出实例 ID 时，应使用输入参数或同栈 `Instance` 的 `InstanceId`，不要猜测开关资源属性，也不要从地址簿数据源取实例 ID。对开关资源使用 `Ref` 的具体返回语义仍以官方定义为准。
- **条件创建**：开关和其目标实例必须处于一致的存在性分支；引用开关的 Outputs 也应使用相同条件。通用语法见 [ROS 条件说明](https://help.aliyun.com/zh/ros/user-guide/conditions)。

创建失败时先区分购买参数、版本容量限制和已有实例唯一性冲突；开启失败时先确认目标实例存在且可用，再检查条件与依赖。`AllFwSwitch` 不证明资产已满足接入前提，也不代表访问控制策略已经配置，实际开关状态、防护效果和费用仍需云端核验。
