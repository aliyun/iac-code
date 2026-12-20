# 排查 SchedulerX 应用分组故障与配置错误

本页处理 `ALIYUN::SchedulerX::AppGroup` 的创建/更新报错、改绑与容量决策、分组已建但任务不下发。可更新性依据 [`AppGroup` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-appgroup)属性表的「允许更新」列，worker 接入与机器状态依据[应用管理文档](https://help.aliyun.com/zh/schedulerx/schedulerx-serverless/user-guide/application-management)，条件语义依据[资源（Resources）](https://help.aliyun.com/zh/ros/user-guide/resources)与[条件（Conditions）](https://help.aliyun.com/zh/ros/user-guide/conditions)。入口见[SchedulerX 产品入口](knowledge://clouds/aliyun/products/schedulerx/schedulerx.md)，字段与输出的通用核对见[复用或创建命名空间与应用分组](knowledge://clouds/aliyun/products/schedulerx/namespace-and-app-group.md)。

## 何时采用

- 为修复分组绑定或容量问题，想直接改 `GroupId`、`Namespace`、`MaxJobs` 或 `ScheduleBusyWorkers` 并期待原分组生效。
- 分组创建/更新报必填缺失、参数类型、属性引用或输出属性错误。
- 分组已创建但任务不下发、worker 不在线，或任务落在非预期分组与命名空间。
- 新建分组前确定容量与归属：哪些取值在创建时定型、事后调整须先确认替代方案。

## 依赖与准备

- 分组由本栈 `ALIYUN::SchedulerX::AppGroup` 创建，或在控制台应用管理创建后作为外部对象引用。
- 归属的命名空间必须先存在：同栈创建时分组 `Namespace` 取 `Fn::GetAtt` 的 `NamespaceUid`，复用时由调用方给实际 UID。
- worker 通过客户端接入分组；没有可用 worker 时任务无法下发，先处理接入与健康问题。
- 既有栈改动以调用方原始模板为唯一基线，最小差异纪律见[任务配置迁移与既有配置保护](knowledge://clouds/aliyun/products/schedulerx/job-migration.md)；模板校验通过不等于云端已生效。

## 第一步：按「允许更新」列分支

先分支再动手。可更新性只看官方属性表的「允许更新」列，不按属性是否必填、控制台能否编辑或「多数属性可调」推断。

- **不可原地更新（否）**：`AppName`、`GroupId`、`Namespace`、`AppKey`、`AppType`、`MaxJobs`、`NamespaceName`、`NamespaceSource`、`ScheduleBusyWorkers`。改这些取值不能按普通调参期待原分组生效，须先评估新建/替换或迁移等替代方案；「否」不证明 ROS 必然自动替换，实际是否替换以官方行为与栈事件为准。
- **可原地更新（是）**：`AppVersion`、`Description`、`EnableLog`、`MonitorConfig`、`MonitorContacts`、`NotificationPolicyName`。
- **创建时定型**：上列「否」项覆盖标识、归属、类型、容量、密钥与繁忙 worker 调度开关，事后都不能原地改；新建分组时先确认命名空间归属、应用类型与预期任务数量（`MaxJobs` 按预期任务数确认），`ScheduleBusyWorkers` 的创建前取舍见[繁忙 worker 调度决策](knowledge://clouds/aliyun/products/schedulerx/app-group-busy-worker-scheduling.md)；事后调整须走替代方案评估，不当原地调参下发。
- 「允许更新」列只给出更新许可，不构成修改授权：未被本次请求点名的既有属性，无论是否允许更新都原样保留。
- 未展开的属性或官方口径变化时以属性表当前列为准，证据不全查[AppGroup 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-appgroup)或 ROS `GetResourceType`。

### 可更新项：原地调整

- 只改被点名属性及其直接必要配套；仅改可更新属性不触发替换。仍回读 `AppGroupId`、下游 `Fn::GetAtt`/栈输出与客户端接入，确认没有其他变更导致重建。
- `AppVersion` 可原地切换，`AppType` 不可更新，选错类型按不可更新项分支确认替代方案；两者类型与官方取值见[字段与输出](knowledge://clouds/aliyun/products/schedulerx/namespace-and-app-group.md)。官方只给取值，未给出 `1`/`2` 的版本与类型语义，不按数字推断能力。
- `EnableLog`、`MonitorConfig`、`MonitorContacts`、`NotificationPolicyName` 改的是日志、监控与通知链路：下发成功不等于日志已采集或告警已生效，按控制台当前配置与实际日志/通知核实。

### 不可更新项：先确认替代方案再动手

按下列顺序确认，方案未确认前不改写模板，也不擅自新建替代分组：

1. **定性与替代方案**：先分清要改的是分组标识、归属命名空间还是任务数量上限。`MaxJobs` 官方描述为「任务的最大数量」，属分组级容量，与单任务实例并发 `MaxConcurrency`、子任务并行度不同层，先分清容量报错出自哪一层（并发与子任务调优见[任务运行治理](knowledge://clouds/aliyun/products/schedulerx/job-governance.md)）；容量不足不能靠原地调大 ROS `MaxJobs` 解决；控制台创建应用时可配任务最大数量与自动扩容，但这不等价于既有 ROS 分组可原地扩容，能否调整查[应用管理文档](https://help.aliyun.com/zh/schedulerx/schedulerx-serverless/user-guide/application-management)或官方 API。与调用方确认新建分组再改绑任务还是维持既有分组、旧分组保留停用还是删除，旧任务的触发与告警链路处置也须在方案中明确。
2. **下游任务改绑范围**：Job 的 `Namespace`、`GroupId` 同样不允许更新，任务侧也是迁移而非改绑调参，见[任务配置迁移与既有配置保护](knowledge://clouds/aliyun/products/schedulerx/job-migration.md)。
3. **客户端初始化所用组 ID**：客户端初始化使用输入的 `GroupId`，与资源返回的 `AppGroupId` 区分；worker 接入的组 ID 与命名空间必须与分组实际取值一致。未同步切换接入与任务时，新分组可能无 worker、旧分组仍承载原任务；`AppKey` 同样不可原地更新，凭据按应用管理文档核对。
4. **`AppGroupId` 下游引用**：逐项列出引用该输出的 `Fn::GetAtt`、`Outputs`、外部系统与客户端使用的组 ID。替换后重新读取 `AppGroupId` 并核对实际组 ID；若组 ID 变化，同步下游引用与外部组 ID 参数，不假定旧值可复用或引用自动迁移。
5. **顺序与旧分组处置**：先完成任务改绑与客户端切换，再处置旧分组；删除应用分组后其关联任务不能再执行。旧分组是否自动删除、任务是否自动改挂，以 ROS 栈事件与官方文档可核实的行为为准，不臆测级联结果。

## 改绑前核对清单

- **归属**：目标命名空间已存在，新分组 `Namespace` 等于其实际 UID；每个改绑 Job 的 `Namespace` 与 `GroupId` 同属该命名空间。归属症状的层级定位见[命名空间排查](knowledge://clouds/aliyun/products/schedulerx/namespace-troubleshooting.md)。
- **标识**：新 `GroupId` 由调用方给定并确认与既有分组不冲突；官方属性表未给额外格式约束，不自造命名规则。输入 `GroupId` 与返回 `AppGroupId` 不混用。
- **接入**：worker 已按新组 ID 与命名空间重新初始化，控制台机器列表可见且健康；客户端机器有健康/繁忙状态，平台默认不向繁忙机器下发任务，这是平台侧行为、不是 ROS 属性默认值。`ScheduleBusyWorkers` 控制是否调度繁忙 worker，官方未给默认值且不可原地更新，未传值不能证明已允许调度繁忙机器；创建前取舍见[繁忙 worker 调度决策](knowledge://clouds/aliyun/products/schedulerx/app-group-busy-worker-scheduling.md)。
- **任务与输出**：改绑任务清单、旧任务处置、`AppGroupId` 引用与外部系统同步项均已确认；新分组 `MaxJobs` 按改绑后的任务总数确认，事后不可原地调大。
- **条件**：资源与输出按同一业务条件启用，按 `Conditions` 中定义的语义匹配，不按条件名猜测；条件为 `false` 时资源不创建，见[按环境复用或条件创建命名空间](knowledge://clouds/aliyun/products/schedulerx/namespace-environment-reuse.md)。
- **共享资源保护**：不为一次改绑擅自重建既有命名空间或改动其他分组；命名空间自身作为变更对象时见[命名空间配置迁移](knowledge://clouds/aliyun/products/schedulerx/namespace-migration.md)。

## 症状 → 检查 → 处置

| 症状 | 检查 | 处置 |
| --- | --- | --- |
| 改了 `GroupId`/`Namespace`/`MaxJobs` 期待原分组生效 | 官方「允许更新」列这三项均为否 | 按「不可更新项」分支先确认替代方案、任务改绑与旧分组处置，不当调参下发，也不把未生效当类型错误反复调值 |
| 分组创建失败，报必填缺失、类型不匹配或输出属性不存在 | 必填三项是否齐备且为 String 取值/参数；参数 `Type` 与 `Fn::GetAtt` 目标是否按资源定义匹配 | 只补缺失项与对应绑定，按[字段与输出](knowledge://clouds/aliyun/products/schedulerx/namespace-and-app-group.md)改正，不重写整份模板 |
| 分组已建但任务不下发、无 worker | worker 初始化所用组 ID 与命名空间是否与分组一致；机器是否在线、是否全部繁忙 | 先修接入与健康问题，不靠改任务重试或时间表达式「修复」；任务侧运行检查见[任务排查](knowledge://clouds/aliyun/products/schedulerx/job-troubleshooting.md) |
| 任务落在非预期分组或命名空间 | Job 的 `GroupId` 是否取同栈 `AppGroupId` 或属于该命名空间的外部分组；分组 `Namespace` 是否取 `NamespaceUid` 而非名称 | 修正绑定，不通过改命名空间 `Name`/`Uid` 绕过；既有 Job 归属不可更新，按迁移确认方案 |
| 栈成功但分组未创建、输出取不到 | 资源与输出绑定的条件在 `Conditions` 中的定义语义是否为真 | 按业务语义改绑被点名的资源与输出，条件定义与未点名绑定不动 |

## 参数与输出错误

报必填缺失、类型不匹配或输出属性不存在时，只补缺失项与对应绑定，不重写整份模板。必填三项、属性类型与参数 `Type` 映射、参数元数据取舍、`AppName` 误绑业务开关、`AppGroupId` 输出归属，以及创建类与只读查询类返回属性的区分，统一见[复用或创建命名空间与应用分组](knowledge://clouds/aliyun/products/schedulerx/namespace-and-app-group.md)的「字段与依赖」「参数与输出」，本页不重复。

## 验证路径

1. 回读模板：被点名属性的绑定、资源与输出的条件、`Fn::GetAtt` 目标逐项对照调用方约束；JSON 能解析或模板校验通过不代表输入符合约束。
2. ROS 栈事件：本次创建/更新是否成功、失败资源是哪一个、是否发生资源替换，不以本地改动推断云端结果。
3. 控制台应用管理：分组当前的组 ID、所属命名空间、任务最大数量与日志/监控配置，以及 worker 机器列表与健康状态。
4. 任务侧：改绑后以任务运行记录确认任务确实下发到预期分组与命名空间。

未查看云端时只列待验证项，不编造错误码或云端结果；来源不可达时用已核对结论并附官方链接，不凭记忆补全未覆盖字段。

## 官方资料

- [`ALIYUN::SchedulerX::AppGroup` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-appgroup)（「允许更新」列、类型与输出属性）
- [SchedulerX 应用管理文档](https://help.aliyun.com/zh/schedulerx/schedulerx-serverless/user-guide/application-management)（分组、worker 接入与机器状态）
- [资源（Resources）](https://help.aliyun.com/zh/ros/user-guide/resources)、[条件（Conditions）](https://help.aliyun.com/zh/ros/user-guide/conditions)（条件定义语义与资源启用）
