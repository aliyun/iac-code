# 规划并创建 SelectDB 实例

把单个 SelectDB 实例及其网络、计费和输出纳入 ROS 生命周期时，使用 `ALIYUN::SELECTDB::DBInstance`；只连接或管理既有实例时复用现有实例信息，按[产品操作文档](https://help.aliyun.com/zh/selectdb/)处理，不要重复创建。产品入口与症状分诊见[云数据库 SelectDB 版](knowledge://clouds/aliyun/products/selectdb/selectdb.md)。

## 资源逻辑 ID 与必填属性

`Type` 固定写 `ALIYUN::SELECTDB::DBInstance`。调用方用业务对象名指代该实例且未另行指定逻辑 ID 时，该名称就是 `Resources` 键使用的资源逻辑 ID；按该逻辑 ID 拼接的参数名、属性参数引用和 `Fn::GetAtt` 第一元素保持同一名称，不要把资源类型名、产品名词、属性名或另一资源的逻辑 ID 当作本实例逻辑 ID，也不要把另一资源的输入当作本实例属性输入。逻辑 ID 未指定时可自选，但必须全栈一致。

由该资源派生的外部参数按调用方要求逐项构造：`Type` 按属性类型映射（integer 用 `Number`，string 用 `String`，对象或列表用 `Json`），调用方明确给出的取值限制写入 `AllowedValues`；未要求的展示或前端字段（如 `Description`、`Label`、`Required`）不添加，必填以不定义 `Default` 表达。按 [ROS Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)，创建资源栈时未传值且无 `Default` 会报错；`Required` 仅在前端展示必填效果，不影响参数校验。

必填属性：`CacheSize` 为 integer；`ChargeType`、`DBInstanceClass`、`EngineVersion`、`VpcId`、`VSwitchId`、`ZoneId` 为 string。该清单已按 [ROS 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-selectdb-dbinstance) 核实，补全本资源必填属性时可直接使用；仅在需要可选属性、条件约束、更新支持或来源冲突时再查官方定义，不要为已核实字段重复查询，也不能推定到其他资源类型或部署模式。

## 网络与依赖

- **复用已有网络**：提供 `VpcId`、`VSwitchId`、`ZoneId`，并核对交换机属于目标 VPC、所在可用区与 `ZoneId` 一致；字符串非空或模板可解析不能证明云端关系正确。
- **同栈创建网络**：声明实际使用的 `ALIYUN::ECS::VPC`、`ALIYUN::ECS::VSwitch` 等资源并用 `Ref` 传标识；引用形成隐式依赖，被引用资源必须已声明，网络资源约束按各自官方 schema 配置。即使同栈创建，`ZoneId` 仍须显式提供；已有可用网络时不为引用形式重复创建。

网络匹配不保证规格可售；创建失败先按[产品入口](knowledge://clouds/aliyun/products/selectdb/selectdb.md)分诊。

## 计费与购买时长

`ChargeType` 取 `Postpaid` 或 `Prepaid`。官方资源定义明确 `Period` 与 `UsedTime` 仅当 `ChargeType` 为 `Prepaid` 时生效且必填；按量付费不把它们当作必填项。`Period` 取 `Year` 或 `Month`，为 string；`UsedTime` 为 integer，不要交换类型。

| `Period` | 含义 | 合法 `UsedTime` |
| --- | --- | --- |
| `Year` | 包年 | 1、2、3、5 |
| `Month` | 包月 | 1–9 |

当前 `GetResourceType` 给 `UsedTime` 的整体 `Range` 为 1–12，这只是外层数值边界，不是两种周期共同适用的合法组合；摘要与资源定义页不一致时以完整官方资源定义页为准。模板可按业务需要收窄计费方式或购买时长，但这种参数限制不是 SelectDB 产品侧的完整枚举。

## 规格、缓存与引擎版本

- **规格**：`DBInstanceClass` 为 string。按 [ROS 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-selectdb-dbinstance)指引调用 `DescribeAllDBInstanceClass` 获取最新规格清单，不凭历史示例或记忆构造；清单不替代目标地域、可用区和引擎版本的可售性确认。
- **缓存**：`CacheSize` 为 integer，当前 `GetResourceType` 摘要边界为 100–4000。现有资料未说明单位，不要自行标注 GB、GiB 或其他单位；单位影响容量设计时先查当前官方定义。
- **版本**：`EngineVersion` 为必填 string；当前 `GetResourceType` 摘要描述默认值为 `4.1`，但不免除显式赋值。官方资源定义页摘录列出 `3.0`、`4.0`，`GetResourceType` 摘要的 `AllowedValues` 又包含 `3.0`、`4.0`、`4.1`；差异未确认前不得固化为白名单，也不能仅凭列表认定当前可创建或可售。
- **数据库类型**：`Engine` 可选，默认值为 `selectdb`，不要误加入必填清单；只有需要显式固定该输入时才设置。

## 可选治理与条件创建

`ResourceGroupId` 需另行确认资源组和权限；`DBInstanceDescription` 用于备注；`Tags` 为对象列表，整体长度 1–20，每项 `Key` 必填、`Value` 可选。未明确要求时不补可选默认值；密码、白名单、连接地址和输出见[配置 SelectDB 访问与连接](knowledge://clouds/aliyun/products/selectdb/configure-access.md)。条件创建时资源与输出遵守同一业务条件，避免实例未创建仍求值输出；通用结构见[ROS 原生模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。
