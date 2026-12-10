# 云防火墙实例选购与创建

返回[云防火墙产品参考](knowledge://clouds/aliyun/products/cloudfw/cloudfw.md)。本专题整理 `ALIYUN::CLOUDFW::Instance` 的创建、订购与容量决策；只保留会改变设计或配置结论的条件，字段全量定义见[官方 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudfw-instance)。

## 何时采用

- **同栈创建**：模板需要创建并购买云防火墙实例，或需要把实例生命周期与开关、模板 Outputs 一起管理时采用。确认输出只有 `InstanceId`，可供 `ALIYUN::CLOUDFW::AllFwSwitch` 或模板 Outputs 引用。
- **复用已有实例**：实例已在云端存在时不要重复创建，也不必为了开启开关重新购买实例；开启开关可直接传入已有实例 ID。`IgnoreExisting` 控制对已存在实例的处理，摘录确认 `False` 时 ROS 执行唯一性检查、实例已存在会报错，其余语义截断，完整行为以官方文档为准。

## 计费与订购

- `PayType` 必填，常用语义值为 `PayAsYouGo`、`Subscription`；官方 AllowedValues 还接受后付费/预付费别名（常见示例 `PostPaid`、`PrePaid` 等）。调用方传入的合法取值应保留原样，不要改写成另一种别名。
- 包年包月属性按需求提供：`Period` 与 `PeriodUnit` 必须配对，`Month` 为 1、3、6，`Year` 为 1、2、3（2 仅年付、6 仅月付合法）；`PeriodUnit` 默认 `Month` 只是默认值说明，未要求时不自动补齐。`AutoRenew` 仅对预付费（`Subscription`）实例有意义，`AutoPay` 控制账单是否自动支付。
- 参数层判断：`PayType` 经 String 参数传入时，参数级 `AllowedValues` 与资源属性枚举是两层约束；若设置参数枚举，须覆盖官方完整别名集合，否则会拒绝调用方的合法别名。参数元数据可用 `AssociationProperty: ChargeType`，完整规范见 [ROS 模板参数](knowledge://clouds/aliyun/products/ros/template-parameters.md)。

## 版本与容量

- `Spec` 取值为 `PremiumVersion`、`EnterpriseVersion`、`UltimateVersion`。高级版（`PremiumVersion`）差异：`IpNum` 为 20–1000（其他版本 20–4000）；`VpcFirewallNum` 被忽略（其余版本 2–500）。
- 带宽与 NAT：`Bandwidth` 10–15000 Mbps，公网处理能力；`VpcBandwidth` 1000–15000 Mbps，VPC 处理能力；两者下限不同，勿混用。`NatBandwidth` 0–1000 Mbps，`NatFirewallNum` 0–20；高级版默认不包含 NAT 防火墙带宽，其他版本默认情况在离线摘录中截断，采购前核对官方文档。
- 日志与增值：`LogStorage` 1000–500000，官方购买参考为 10M 公网带宽、存储 6 个月日志建议 1000GB；`LogAnalysis` 用于需要更长存储时间或满足特定要求的场景，实例默认含 7 天免费日志存储与审计，完整启用条件截断。`AclExtension` 0–50000，用于版本默认访问控制授权规格不足时购买全局扩展；`MultiAccountManagement` 与 `AccountNum` 用于企业多账号统管，`AccountNum` 范围未在离线摘要中给出，设置前查询官方 schema。

## 输出与依赖

实例已确认的 `Fn::GetAtt` 输出只有 `InstanceId`。同栈创建后由开关引用时，使用最短局部片段（占位符按实际命名替换）：

```json
"InstanceId": { "Fn::GetAtt": ["<实例逻辑ID>", "InstanceId"] }
```

## 易错边界

- 不要从实例取 `GroupUuid` 等未确认输出；`Ref` 与 `Fn::GetAtt` 的目标区别见主入口“引用与输出边界”。
- `Period` 与 `PeriodUnit` 不合法组合（如 `Month` 配 2、`Year` 配 6）属于配置错误；涉及版本差异的字段先核对 schema。
- 按用户明确要求写入属性，即使取值等于服务默认值；未要求的可选默认值不主动补齐，每个资源仍显式写出 `Properties`。

来源：[ALIYUN::CLOUDFW::Instance 官方 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudfw-instance)。
