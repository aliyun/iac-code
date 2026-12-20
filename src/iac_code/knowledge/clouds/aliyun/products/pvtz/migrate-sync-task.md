# 迁移主机名同步任务：纳管、换绑与移出栈（ALIYUN::PVTZ::SyncEcsHost）

返回[云解析 PrivateZone 入口](knowledge://clouds/aliyun/products/pvtz/pvtz.md)。本页处理纳管栈外既有任务、换绑目标域名、移出栈管理。字段约束、开关语义与跨账号前提见[同步 ECS 主机名专题](knowledge://clouds/aliyun/products/pvtz/sync-ecs-hostname.md)；暂停（`Status: OFF`）、改引用参数、改挂条件或改未部署草稿不属于迁移，按同步专题第 5 节判定。转发规则的同类操作与通用保留流程见[管理模式切换专题](knowledge://clouds/aliyun/products/pvtz/switch-rule-management.md)：两者资源不同，输入、输出与复用路径不可互相套用。

## 先判动作类型：更新、替换还是移除

按官方“允许更新”列判定（[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pvtz-syncecshost)）：

- **原地更新**：`Status` 在 `ON`/`OFF` 间切换、`Regions` 增减地域、项内 `RegionId`/`UserId` 变更均允许更新（修改更新：任务不重建、物理 ID 不变、无需保留策略）；均不必走迁移流程，更新后按新清单或开关核对。
- **换绑须替换**：`ZoneId` 必填且不允许更新，换绑其他域名须按新任务（新 `ZoneId`）创建并替换/删除旧任务；允许替换更新时，不可更新属性变更按删除重建执行、物理 ID 变化（[CreateChangeSet](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-createchangeset)）。
- **暂停≠替换≠移除**：暂停用 `Status: OFF`，任务与配置保留、改回 `ON` 即恢复（关闭后记录去留未明确，见同步专题第 4 节）；换绑是删除重建，官方未明确替换时 `Retain` 是否保留旧任务，按可能删除处理并用更改集核实；移除声明、条件由真变假或切走分支都按可能移除处理（官方未明确条件翻假的删除结论，勿默认安全），步骤见下文“先保留、后切换”。保留配置用 `OFF`、保留任务实体用 `Retain` 加更改集，两者不可互替；三者都不保证主机名记录自动清理或保留。
- **防误替换**：原地更新时，更改集显式设 [`ReplacementOption: Disabled`](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-createchangeset)（官方默认，不允许替换；仅 `ChangeSetType: UPDATE` 生效，修改优先于替换），防误改 `ZoneId` 删除重建旧任务。被拒后回查属性与迁移意图，不盲目改 `Enabled` 重试。
- **改逻辑 ID 或加 `Count` 不是无害重命名**：资源名唯一，加 `Count` 会改名并引发删除，旧资源名对应的任务按移除语义处理（[Resources](https://help.aliyun.com/zh/ros/user-guide/resources)）；改名或另建资源时逐处核对下游 `Ref` 目标（本资源无 `Fn::GetAtt`，见同步专题第 7 节）。

## 迁移前核实清单（先只读，后变更）

1. **现网任务现状**：`DescribeSyncEcsHostTask` 以 `ZoneId`（必填）取单个任务详情，任务按 `ZoneId` 标识、无独立任务 ID，`RequestId` 是请求标识不是任务 ID（[API](https://help.aliyun.com/zh/dns/api-pvtz-2018-01-01-describesyncecshosttask)）；响应地域字段与 ROS `Regions` 的映射见同步专题第 3 节。记录变更前 `Status` 与地域清单作为输入现值：首次纳管按现值原样写入，接管与改配置分两次更新，避免以默认值覆盖现网配置或纳管即改现网行为（`ON` 的分钟级覆盖见同步专题第 4 节）。
2. **栈内对应关系**：本资源无 `Fn::GetAtt`，`Ref` 返回值官方未列出；用更改集 `ResourceChange.PhysicalResourceId` 或 `GetStackResource` 返回的 `PhysicalResourceId`（[GetStackResource](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-getstackresource)）核对逻辑 ID 对应哪条现网任务，勿凭属性输出或把 `RequestId` 当任务 ID。同一 `ZoneId` 只由一个栈声明，已属他栈按下文跨栈迁移路径处理，勿重复声明。
3. **目标域名生效范围**：换绑或新增地域前，目标域名须已关联 ECS 所在 VPC（`ALIYUN::PVTZ::ZoneVpcBinder`，见[VPC 关联专题](knowledge://clouds/aliyun/products/pvtz/bind-zone-vpcs.md)）；跨账号地域项先完成账号关联与 RAM 角色（同步专题第 6 节）；新地域清单仍按同步专题第 3 节准入。
4. **记录基线**：`OFF`、删除任务对已生成主机名记录的去留官方未明确；用 `DescribeZoneRecords`（`Tag` 取 `ecs`）记录基线并比较变更前后，勿据此设计自动清理（[API](https://help.aliyun.com/zh/dns/api-pvtz-2018-01-01-describezonerecords)）。
5. **回退方式**：先确定回退是改回 `Status`/`Regions`（原地更新）还是重建任务（换绑已替换），两者代价不同。

## 纳管既有任务：导入未列入，先查现状

- **导入与偏差检测**：[官方支持清单](https://help.aliyun.com/zh/ros/user-guide/resource-types-that-support-drift-detection-and-resource-import)的 PrivateZone 分节当前仅列 `ALIYUN::PVTZ::Zone`，未列 `SyncEcsHost`。现阶段不要按“同步任务可导入”规划纳管，也不要指望偏差检测发现栈外改动；清单随发布更新，执行前逐条复核，勿把 `Zone` 的支持外推到本类型。
- **资源场景纳管**：[资源场景支持清单](https://help.aliyun.com/zh/ros/user-guide/resource-types-supported-by-scenarios)的 PrivateZone 行支持复制/纳管/迁移，但支持范围按资源类型逐条列出，未确认覆盖本类型；纳管场景本身仍以资源导入方式创建资源栈（[资源纳管场景](https://help.aliyun.com/zh/ros/user-guide/use-a-scenario-to-manage-resources)）。执行前以现网清单或 `GetFeatureDetails`（`Feature=TemplateScratch`）复核，未确认前不按该路径纳管。
- **本资源用于新增任务**：官方定义“用于新增主机名同步任务”；`UpdateSyncEcsHostTask` 按域名维度“新增或更新”（[API](https://help.aliyun.com/zh/dns/api-pvtz-2018-01-01-updatesyncecshosttask)），对同一 `ZoneId` 再声明不是另建独立任务；ROS 新建遇同域名既有任务是报错还是覆盖官方未明确，勿假定写入既有 `ZoneId` 即接管。先在测试域名或变更窗口验证，并设 `DeletionPolicy: Retain`，避免栈删除误删现网任务。
- **无已核实只读数据源**：读取既有任务用 `DescribeSyncEcsHostTask`，勿臆造 `DATASOURCE::PVTZ::SyncEcsHost`；数据源类型查官方资源类型索引或 `GetResourceType`。
- **不能导入时的可选路径**：①保持栈外维护——模板不声明该任务，用只读 API 核对现状，栈不接管生命周期；②由栈接管——按上条先验证创建行为并设 `Retain`；③迁到另一栈——一个资源只能存在于一个资源栈，先以 `Retain` 从本栈移出再导入目标栈（[移动资源](https://help.aliyun.com/zh/ros/user-guide/move-a-resource-between-stacks)），导入不支持时此路不通。若未来列入导入，按[管理模式切换专题](knowledge://clouds/aliyun/products/pvtz/switch-rule-management.md)“保留后归属与导入核实”的导入前提执行。
- 纳管后，栈删除、条件翻转与移除声明都会按移除语义作用于现网任务：先设保留策略，再把任务交给栈。

## 换绑与移出栈：先保留、后切换

沿用 ROS 通用保留与更改集语义（[Resources](https://help.aliyun.com/zh/ros/user-guide/resources)、[移除资源](https://help.aliyun.com/zh/ros/user-guide/remove-a-resource-from-a-stack)、[更改集](https://help.aliyun.com/zh/ros/user-guide/change-set-management/)；通用核对步骤另见[管理模式切换专题](knowledge://clouds/aliyun/products/pvtz/switch-rule-management.md)），同步任务的差异如下：

1. **先设 Retain**：移除时 `DeletionPolicy: Delete` 会删除任务，`Retain` 仅移出栈、任务保留；未设置勿假定默认保留，官方移除流程要求先补 `Retain`。待移除/换绑资源未设策略或为 `Delete` 时，先单独更新为 `DeletionPolicy: Retain` 并执行（与 `Type`、`Properties` 同级，不写进 `Properties`）。更改集中该资源应为 `Action: Modify`、变更目标含 `DeletionPolicy`；已是 `Retain` 可直接下一步，仍须更改集确认。
2. **更改集确认旧任务不被误删**：再做移除声明、条件翻转或换绑那次更新，预览 `ResourceChange`（[数据结构](https://help.aliyun.com/zh/ros/user-guide/data-structures)）：`Action` 取 `Add`/`Modify`/`Remove`，`Remove` 官方释义“释放资源”，不能仅凭它断定任务被删或被留，须结合 `DeletionPolicy`；`Modify` 看 `Replacement`（`True` 替换、`Conditional` 可能替换、`False` 不替换）；用 `PhysicalResourceId`（`Modify`/`Remove` 时有效）核对目标任务；物理 ID 格式官方未列，归属用 `DescribeSyncEcsHostTask` 按 `ZoneId`/`Status`/地域清单核对。策略未设/为 `Delete`、无法排除替换或无法确认保留时停止。换绑那次更新不要同时改其他不可更新项。
3. **更改集不校验执行安全**：不检查不支持更新属性、配额或权限，也不单独证明旧任务保留或记录去留；预览通过≠执行安全，须结合已生效 `Retain` 与执行后查询。
4. **执行后复核**：按 `ZoneId` 用 `DescribeSyncEcsHostTask` 确认任务仍在、`Status`/`Regions` 与预期一致；记录用 `DescribeZoneRecords`（`Tag` 取 `ecs`）比较前后。读不到先核对 `ZoneId` 与是否被删除，不盲目新建“恢复”；同域名新建行为未明确，见纳管节。
5. **整栈删除**：`Retain` 始终保留；`Delete` 是否保留由 `DeleteStack.RetainResources` 决定（[Resources](https://help.aliyun.com/zh/ros/user-guide/resources)）。保留式移出不等于关闭同步：任务仍按原 `Status` 运行；要停同步先栈内更新 `Status: OFF` 并核实，再设 `Retain` 移出，移出后只能靠栈外 `UpdateSyncEcsHostTask` 或控制台关停。
6. **移出后归属**：任务不再由本栈维护，开关、地域与删除交栈外流程；模板里不能再 `Ref` 该逻辑 ID。
7. **换绑另建优先**：需要保留旧任务时，不在同一逻辑资源上改 `ZoneId`：旧资源保持不动，为新 `ZoneId` 新增逻辑资源另建任务（新域名须先关联目标 VPC，见迁移前清单第 3 步）；按 `DescribeZoneRecords`（`Tag` 取 `ecs`）确认新域名下主机名记录已生成，再暂停或删除旧任务。确要替换旧任务时，先记录现值，再用更改集确认 `Replacement` 与旧资源动作符合预期，不依赖 `Retain` 在替换中保留旧任务；换绑不迁移记录，记录去留按迁移前清单第 4 步核对。

## 官方资料

- [SyncEcsHost 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pvtz-syncecshost)：允许更新列与无返回值。
- [Resources](https://help.aliyun.com/zh/ros/user-guide/resources) / [移除资源](https://help.aliyun.com/zh/ros/user-guide/remove-a-resource-from-a-stack) / [移动资源](https://help.aliyun.com/zh/ros/user-guide/move-a-resource-between-stacks)：保留策略与跨栈前提。
- [CreateChangeSet](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-createchangeset) / [数据结构](https://help.aliyun.com/zh/ros/user-guide/data-structures)：`ReplacementOption` 与 `ResourceChange`。
- [导入支持清单](https://help.aliyun.com/zh/ros/user-guide/resource-types-that-support-drift-detection-and-resource-import) / [资源场景支持清单](https://help.aliyun.com/zh/ros/user-guide/resource-types-supported-by-scenarios) / [资源纳管场景](https://help.aliyun.com/zh/ros/user-guide/use-a-scenario-to-manage-resources)：纳管与导入核实。
- [DescribeSyncEcsHostTask](https://help.aliyun.com/zh/dns/api-pvtz-2018-01-01-describesyncecshosttask) / [UpdateSyncEcsHostTask](https://help.aliyun.com/zh/dns/api-pvtz-2018-01-01-updatesyncecshosttask) / [DescribeZoneRecords](https://help.aliyun.com/zh/dns/api-pvtz-2018-01-01-describezonerecords)：现状、栈外维护与记录比较。
