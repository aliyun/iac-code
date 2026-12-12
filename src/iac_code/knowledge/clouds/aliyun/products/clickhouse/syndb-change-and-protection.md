# 同步任务配置变更与既有实例保护

回[云数据库ClickHouse 入口](knowledge://clouds/aliyun/products/clickhouse/clickhouse.md)。字段结构与最小片段见[同步任务字段核对](knowledge://clouds/aliyun/products/clickhouse/syndb-sync-fields.md)，集群查询输出见[已有集群信息查询](knowledge://clouds/aliyun/products/clickhouse/dbcluster-datasource.md)。

## 何时采用

RDS MySQL 到云数据库ClickHouse 社区兼容版的同步任务已随资源栈上线，现在需要修改两侧数据库账号口令、同步表清单、每秒同步行数上限，或忽略不支持表结构的开关；把口令等属性的 `Ref` 从模板中一个已声明参数切换到另一个已声明参数（例如改用预置的替换口令参数），也属于这里的配置变更。这类变更不能按“改参数值即生效”处理。

## 先分清变更层级：模板改写还是栈更新

- 只交付模板文本时（例如把 SynDb 某个属性的 `Ref` 从旧参数改指向另一个已声明参数），变更停留在模板层面；云端同步任务要等 `UpdateStack` 或执行更改集才受影响（[使用更改集更新资源栈](https://help.aliyun.com/zh/ros/user-guide/create-a-change-set)）。这类改写按需求指定的引用目标落实，SynDb 其余属性与两侧实例资源保持原样，不必因“属性不允许更新”而新建或删除同步任务。
- “允许更新=否”约束的是栈更新时该属性能否原地生效，并不禁止编辑模板文本；但把 `CkPassword` 等属性的 `Ref` 切换到另一参数仍是该属性的取值变更，对已上线栈执行更新时受同一约束，按下文“新建承接，再稳妥下线”处理。
- 改指向已有参数前，确认该参数已在 `Parameters` 声明且类型与属性匹配（口令为 `String` 且 `NoEcho: true`）；`Ref` 只能引用模板内声明的资源或参数（[Ref 函数](https://help.aliyun.com/zh/ros/user-guide/ref)）。旧口令参数不再被引用时是否移除按需求决定，需求要求保留既有字段就原样保留。

## 不可原地变更的配置

[官方 `ALIYUN::ClickHouse::SynDb` 文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-clickhouse-syndb)中，全部必填与可选属性的“允许更新”列均为“否”，按决策分组如下：

- 两侧账号与口令：`CkUserName`、`CkPassword`、`RdsUserName`、`RdsPassword`。口令轮换同样属于配置变更，不能指望更新栈参数后旧任务自动使用新口令。
- 连接目标与网络：`DbClusterId`、`RdsId`、`ClickhousePort`、`RdsPort`、`RdsVpcId`、`RdsVpcUrl`。换目标集群或换源实例等价于换同步关系。
- 同步范围与行为：`SynDbTables`（含项内 `Schema`、`Tables`，同样不允许更新）、`SkipUnsupported`、`LimitUpper`。

ROS 通用机制是：属性不支持直接修改时，可借助“替换更新”删除资源后重新创建，资源物理 ID 会变化（[如何替换更新资源](https://help.aliyun.com/zh/ros/user-guide/perform-a-replacement-update-for-a-stack-resource)）；是否启用替换更新是更新/更改集配置中的显式选项（[使用更改集更新资源栈](https://help.aliyun.com/zh/ros/user-guide/create-a-change-set)）。SynDb 在具体栈更新中是否触发替换、替换后云端同步任务如何表现，须以官方文档与 ROS `GetResourceType`（`product="ros"`、`action="GetResourceType"`、指定 `ResourceType`）核实，本页不预设替换效果或云端结果。

## 变更前评估对既有集群与 RDS 实例的影响

- 先分清实例归属：集群与 RDS 实例若声明在同一模板内，它们的生命周期受本栈更新与删除影响；若来自其他栈或外部复用、本栈只经参数引用其 ID，删除或替换 SynDb 资源只影响同步任务本身，不会删除外部实例，但仍须确认本次变更内容只触及目标同步任务；实例由其他栈管理时，在所属栈做保护，不要为改一个同步任务而删栈重建。
- SynDb 本身不创建集群或实例，但若发生替换更新，会重建同步任务本身，带来同步中断窗口；目标表已有数据与新任务写入如何衔接、是否重复写入，需在业务侧确认，不据模板推断云端结果。
- 用更改集预览影响：`CreateChangeSet` 指定 `ChangeSetType` 为 `UPDATE`，可在更新生效前预览哪些资源会被修改、替换或删除，执行更改集后更新才真正生效；预览出现既有实例被删除或替换时，先改模板再重新预览。
- 换口令或换连接目标前，确认数据库侧账号、端口与内网地址（`RdsVpcId`/`RdsVpcUrl`）连通性已具备，避免新任务建好却无法同步。
- 口令轮换时点：旧任务仍使用旧账号口令，任一侧数据库先改密码可能使旧任务同步失败；把两侧密码变更时点与新旧任务切换统筹排序，避免长时间同步失败窗口。

## 避免既有实例被误删

- 资源级删除策略：`DeletionPolicy` 取 `Delete` 时，从栈移除资源的同时删除资源本身；取 `Retain` 时保留资源本身。对模板内声明的既有 ClickHouse 集群与 RDS 实例资源写 `DeletionPolicy: Retain`（[资源（Resources）](https://help.aliyun.com/zh/ros/user-guide/resources)）。
- 与 `DeleteStack` 的 `RetainResources` 关系：模板中 `DeletionPolicy: Retain` 的资源，不论是否加入 `RetainResources` 都会保留；`DeletionPolicy: Delete` 的资源是否保留由 `RetainResources` 是否包含它决定。
- 栈级删除保护：资源栈的删除保护可在控制台开关（已启用/已禁用）或经 [SetDeletionProtection](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-setdeletionprotection) 设置，需要 `ros:SetDeletionProtection` 权限；处于删除状态的栈不能启用，嵌套栈的删除保护始终随父栈、须在父栈操作（[启用删除保护](https://help.aliyun.com/zh/ros/user-guide/enable-deletion-protection)）。
- 资源栈策略（StackPolicy）：对栈内实例资源按逻辑 ID 或资源类型 `Deny` `Update:Modify`、`Update:Delete`（或 `Update:*`），防止更新期间误改误删；资源栈策略只在栈更新过程中适用，不是访问控制，重叠语句中 `Deny` 始终覆盖 `Allow`。`Update:Replace` 是官方保留动作、目前暂不支持，不能靠它挡住替换更新；替换影响仍以更改集预览核实（[如何使用资源栈策略](https://help.aliyun.com/zh/ros/user-guide/stack-policies)）。
- 更新期临时策略：`UpdateStack` 支持 `StackPolicyDuringUpdateBody` / `StackPolicyDuringUpdateURL` 在更新期间临时覆盖资源栈策略，仅在更改集类型为 `UPDATE` 时生效，不会永久更改原策略（[UpdateStack](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-updatestack)）。
- 边界：`DeletionPolicy` 的官方语义针对“从栈移除资源/删除资源栈”场景，官方文档未说明它是否约束替换更新；不要把它当作替换更新的兜底，保护动作要落在实例资源上，并用更改集预览确认实际影响。

## 变更步骤：新建承接，再稳妥下线

1. 冻结现状：记录旧同步任务的逻辑 ID 与参数、目标集群与 RDS 实例 ID、`SynDbTables` 清单、`LimitUpper`、`SkipUnsupported`，并确认两侧实例归属（同栈/跨栈/外部）。
2. 先加保护：对模板内的集群与 RDS 实例资源设置 `DeletionPolicy: Retain`，必要时启用栈删除保护；外部实例不在本栈声明为资源。
3. 新建任务承接新配置：用新的资源逻辑 ID 承载新配置；新口令、新表清单、新限流或新开关可新建参数，也可 `Ref` 模板中已声明的参数（如预置的替换口令参数），口令参数须 `NoEcho: true`；`DbClusterId`/`RdsId` 仍指向同一批既有实例，`SkipUnsupported` 显式布尔，`SynDbTables` 不超过 10 项且项内按官方结构填写。
4. 更改集预览：确认变更只创建新同步任务，旧任务与既有实例资源没有删除或替换动作；有疑点先修模板再预览，不直接执行。
5. 切换与观察：新任务上线后经 `Fn::GetAtt` 核对 `DbClusterId`、`RdsId`、`SynDbs` 输出与预期一致，在业务侧确认同步进度与目标表数据衔接，再决定旧任务下线时机；避免新旧任务长期对同一目标表重复写入，尽量缩短并行窗口，具体行为需业务与云端核实。
6. 下线旧任务：先把 `Outputs`、其他资源或 `DependsOn` 中对旧逻辑 ID 的 `Ref`/`Fn::GetAtt` 引用改指向新任务或一并移除（`Ref` 只能引用模板内声明的资源或参数，见[官方 Ref 函数文档](https://help.aliyun.com/zh/ros/user-guide/ref)，移除旧资源后残留引用会使模板无效），再从模板移除旧 SynDb 资源（实例资源保留 `Retain`），再次用更改集确认删除范围只含旧任务，执行后核对既有集群与 RDS 实例仍在。若需保留旧任务实体用于审计，可先对旧任务设 `DeletionPolicy: Retain` 再移除；`Retain` 只保留实体，资源从此脱离栈管理、后续生命周期需自行管理，旧任务不会因此自动停止，脱离栈后的运行状态与停止方式按官方文档或控制台核实。

## 可离线检查的校验点

- 模板可解析为 JSON，`ROSTemplateFormatVersion` 为 `2015-09-01`，资源类型拼写为 `ALIYUN::ClickHouse::SynDb`。
- 新任务 8 项必填齐全；`SkipUnsupported` 为显式布尔；`SynDbTables` 为列表且不超过 10 项，项内含 `Schema` 与 `Tables`；新口令参数为 `NoEcho: true`。
- `Fn::GetAtt` 只取 `SynDbs`、`DbClusterId`、`RdsId`；跨资源引用时数据源侧写 `DBClusterId`、SynDb 侧写 `DbClusterId`。
- 模板内既有集群与 RDS 实例资源带 `DeletionPolicy: Retain`；对比变更前后模板，除新增任务与移除旧任务外，既有集群、RDS 及其他无关资源的定义逐字保留，没有其他资源被顺带删除或改名。
- 移除旧任务后，模板中不再残留对旧逻辑 ID 的 `Ref`/`Fn::GetAtt`/`DependsOn` 引用（含 `Outputs` 与其他资源）；引用已改指向新任务或随旧任务一并移除，模板可离线解析且无悬空引用。
- 引用改写类变更：目标 `Ref` 指向 `Parameters` 中已声明的参数或模板内资源，类型与属性匹配；除目标属性的引用表达式外，其余参数、资源、输出与条件定义逐字保留，SynDb 其余属性与两侧实例资源未被顺带改动；模板改写不代表云端同步配置已变更。
- 未执行 `ValidateTemplate`、更改集或部署时如实说明；云端替换与删除结果以更改集预览和实际执行核实，本页校验不代表部署或运行时健康。

## 官方资料

- `ALIYUN::ClickHouse::SynDb`（属性与“允许更新”标注、返回值）：https://help.aliyun.com/zh/ros/developer-reference/aliyun-clickhouse-syndb
- ROS 资源与 `DeletionPolicy`：https://help.aliyun.com/zh/ros/user-guide/resources
- `Ref` 函数（只能引用模板内声明的资源或参数）：https://help.aliyun.com/zh/ros/user-guide/ref
- 资源栈策略：https://help.aliyun.com/zh/ros/user-guide/stack-policies
- 替换更新：https://help.aliyun.com/zh/ros/user-guide/perform-a-replacement-update-for-a-stack-resource
- 更改集预览：https://help.aliyun.com/zh/ros/user-guide/create-a-change-set
- 栈删除保护：https://help.aliyun.com/zh/ros/user-guide/enable-deletion-protection 、https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-setdeletionprotection
- 更新期临时资源栈策略：https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-updatestack
