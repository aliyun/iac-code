# 创建或复用 DTS 实例

## 何时采用

需要在 ROS 栈内购买 DTS 实例承载迁移、同步或订阅链路，或为已有任务购买承载实例时，使用 `ALIYUN::DTS::Instance`。实例已存在且只需作业信息时，改走[查询 DTS 迁移作业](knowledge://clouds/aliyun/products/dts/query-dts-migration-job.md)。类型与规格形态先见[选择 DTS 传输能力与实例形态](knowledge://clouds/aliyun/products/dts/choose-dts-capability.md)。

## 依赖与前提

- 必填 `InstanceClass`、`PayType`、`Type`，均显式写入 `Properties`；已知字段为平铺属性，未展开的嵌套配置不得凭字段名或 API/SDK 参数推断层级（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dts-instance)）。
- 新建链路：官方 Note 明确 `SourceRegion` 与 `JobId` 二选一；`DestinationRegion` 的同类条件说明在摘录中截断，跨地域新购时按完整资源定义核对。
- 复用已有任务：填 `JobId`。摘录明确指定 `JobId` 后无需 `SourceRegion`、`DestinationRegion`；其余源/目标端点字段的省略清单截断，依赖时查官方定义。
- 端点引擎：`SourceEndpointEngineName`/`DestinationEndpointEngineName` 摘录仅确认 `MySQL`（RDS MySQL 或自建 MySQL），属常见示例，完整枚举查官方定义。

## 计费与购买时长

- `PayType` 必填，文档规范值 `PrePaid`（包年包月）、`PostPaid`（按量付费）。官方 schema 另接受别名，如 `PayAsYouGo`、`PayOnDemand`、`Subscription`、`Prepaid`；完整 AllowedValues 见官方资源定义。无明确要求时用规范值。
- 包年包月把 `Period`/`UsedTime` 作为购买时长配套检查：`Period` 取 `Month`/`Year`；`UsedTime` 在 `Period=Month` 时取 1–9。摘录 Note 指向预付费条件，但完整必填条件与 `Year` 档取值截断，采用前查官方定义；不要把时长字段套用到按量付费配置。
- `AutoPay`：摘录描述涉及实例到期续费，取值与完整语义截断，启用前核对官方文档。
- `AutoStart`：购买后是否自动启动任务，`false`（默认）/`true`。
- 其他可选能力按需填写：`ResourceGroupId` 为资源组 ID；`InsightModule` 控制是否启用洞察模块。不主动补齐未要求的默认值。

## 输出与下游依赖

- `Fn::GetAtt` 可用输出：`InstanceId`、`JobId`。输入属性 `JobId` 是复用的已有任务 ID，输出属性 `JobId` 是实例关联的任务 ID，含义不同。
- 摘录未给出 `Ref` 该资源的返回值；需要实例 ID 时用 `Fn::GetAtt` 取 `InstanceId`。
- 同栈串联只读查询时，把 `InstanceId` 接入数据源的 `DtsInstanceId`；接线与输出命名见[查询 DTS 迁移作业](knowledge://clouds/aliyun/products/dts/query-dts-migration-job.md)。

## 容易踩什么坑

- `JobId` 是任务 ID，不是实例 ID；下游数据源要接 `InstanceId`。
- “指定 `JobId` 后无需地域”不等于所有端点字段都可省略；完整清单查官方定义。
- 包年包月、Serverless、专属集群、订阅计费的配套字段不同，不跨形态混填。
- 输出属性只能用官方清单或 schema 确认的名称；作业状态、作业名称类字段须先经 ROS `GetResourceType` 核实。
- 依赖截断字段（`AutoPay` 语义、`DatabaseCount` 必填条件、端点引擎完整枚举、`Period` 完整条件、`UsedTime` 的 `Year` 取值、`JobId` 省略清单）时，先查官方资源定义，不引入未核实参数值。
