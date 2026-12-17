# 更新原栈前预览变更并保护存量实例

本文说明改完模板、更新承载生产数据的原栈之前，如何用 ROS 更改集预览本次更新的实际影响，如何理解替换更新对旧资源与物理 ID 的处置，以及如何用资源栈策略保护存量 `ALIYUN::TSDB::HiTSDBInstance` 不被误更新或误删。返回 [时间序列数据库 TSDB 产品入口](knowledge://clouds/aliyun/products/tsdb/tsdb.md)。实例逐字段的原地调整与迁移分流、迁移核对清单见[存量 TSDB 实例配置变更与迁移核对](knowledge://clouds/aliyun/products/tsdb/instance-config-migration.md)。

## 何时采用

- 运维准备“改模板 → 直接更新原栈”，而栈内实例承载生产数据时，先按本文预览与保护，再决定是否执行。
- 本次变更涉及不可更新属性，或不确定更新会不会删除、替换实例时。
- 多人运维下需要防止关键资源被误更新、误从模板中移除时。
- 本文是资源栈层面的通用机制，不改变各资源属性表的“允许更新”标记，也不证明数据可迁移、目标规格可售或新实例可创建。

## 用更改集预览本次更新

[什么是更改集](https://help.aliyun.com/zh/ros/user-guide/change-set-management/)说明：更改集可校验资源是否能够更新、预览更新对资源栈的影响（例如是否会删除或替换关键资源）；只有执行更改集后更新才生效，执行前可检查和修改模板。

- 操作顺序：改模板 → 创建更改集 → 查看变更明细 → 确认没有意外的删除或替换 → 执行更新。创建更改集成功不等于已执行，也不等于变更可行。
- 预览后若还要改模板，按官方说明另建一个更改集重新预览，不要沿用上一次预览结论执行。
- [查看更改集](https://help.aliyun.com/zh/ros/user-guide/view-a-change-set)可看基本信息、更改记录、模板与 JSON 更改。`GetChangeSet` 返回的 `Changes[].ResourceChange` 给出 `ResourceType`、`LogicalResourceId`、`PhysicalResourceId`、`Action`、`Replacement`，`Details[].Target` 给出 `Name`、`Attribute` 与 `RequiresRecreation`。逐项核对目标实例资源的这些字段，判断本次更新是否会重建实例。
- 官方返回示例以 `ALIYUN::ROS::WaitConditionHandle` 演示字段结构，其中 `Action`、`Replacement`、`RequiresRecreation` 分别取 `Modify`、`False`、`Never`。这是示例取值，不是完整枚举，也不是 TSDB 实例的变更结论；完整取值以官方更改集数据结构为准。
- 预览显示实例将被替换或删除时停止执行，回到迁移核对。预览反映的是本次提交的模板与参数的全部差异，不只是本次意图改动的那几项。
- 预览不校验产品侧售卖、规格库存、账号权限与数据迁移能力，这些仍按[TSDB 实例选型与创建边界](knowledge://clouds/aliyun/products/tsdb/instance-provisioning.md)核对。

## 替换更新意味着什么

[如何替换更新资源](https://help.aliyun.com/zh/ros/user-guide/perform-a-replacement-update-for-a-stack-resource)说明：修改支持直接更新的属性时，原有资源保留、资源物理 ID 不变；属性不支持直接修改时，可通过替换更新删除资源后重新创建，资源物理 ID 会发生变化。控制台更新资源栈时需在“配置资源栈”区块显式开启替换更新（官方示例为 `ALIYUN::ECS::VSwitch` 的 `CidrBlock`）。

- 属性表标“否”不等于 ROS 一定自动替换：替换更新是需要显式开启的功能。未开启时该属性变更如何处理，官方文档未说明，保持待查，以更改集预览和官方当前文档为准。
- 对 TSDB 实例，替换意味着旧实例被删除、按目标配置新建实例，实例 ID 等物理 ID 变化：连接地址、栈内 `InstanceId` 引用、白名单与网络配置都要按新实例重新核对。
- 旧实例中的数据如何处置，官方替换更新文档未说明，不假定自动保留、自动迁移或自动删除；数据迁移与回退安排按迁移核对清单确认后再执行。
- 替换等同再新建一个实例，仍受 TSDB 停售提示与目标账号、地域可创建安排约束，见[TSDB 实例选型与创建边界](knowledge://clouds/aliyun/products/tsdb/instance-provisioning.md)。

## 用资源栈策略保护存量实例

[资源栈策略](https://help.aliyun.com/zh/ros/user-guide/stack-policies)说明：策略是与资源栈关联的 JSON/YAML 文档，定义可对指定资源执行的更新操作；未设置时允许更新所有资源，设置后默认拒绝未显式允许的更新，`Deny` 始终覆盖 `Allow`；每个资源栈只能定义一个策略，一个策略可保护多个资源。

- `Action` 可取 `Update:Modify`（不中断或部分中断的更新）、`Update:Delete`（删除资源的更新，从模板中移除资源也需要该操作）、`Update:*`（全部更新操作）。官方注明 `Update:Replace` 为保留功能、目前暂不支持替换功能，不要靠 `Deny` 加 `Update:Replace` 保护实例不被替换。
- 保护做法：对承载生产数据的实例资源写 `Deny` 语句覆盖需要禁止的更新操作，日常变更只 `Allow` 明确允许的资源与操作；确需变更受保护实例时，用临时覆盖策略只放开本次目标资源。
- 临时覆盖：控制台在“配置资源栈”区块输入，API 侧对应 [UpdateStack](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-updatestack) 的 `StackPolicyDuringUpdateBody`、`StackPolicyDuringUpdateURL`；仅本次更新生效，不永久改变策略。资源栈已有策略时，必须为本次要更新的受保护资源显式 `Allow`；不要用一条 `Allow` 加 `Update:*` 覆盖全部资源，那等于在本次更新内放弃保护。
- 策略不区分属性是否“允许更新”：对实例设置 `Deny` 后，`InstanceAlias`、`SecurityIpList` 这类可原地更新的调整同样会被拒绝。确需调整时用临时覆盖策略只放开本次目标资源与所需操作，不要为一次小改动放开全栈，也不要把策略拒绝误判为属性不可更新而改走重建流程。
- 依赖联动：官方说明 ROS 会自动更新引用了被更新资源的其他资源，这些资源若受资源栈策略关联，需具备相应权限。替换实例会牵动引用其 `InstanceId` 的 `ALIYUN::TSDB::InfluxDBDatabase`、`ALIYUN::TSDB::InfluxDBUser`，需一并盘点，见[组织 TSDB 实例、数据库与用户](knowledge://clouds/aliyun/products/tsdb/resource-relationships.md)。
- 边界：策略仅在资源栈更新过程中适用，是防止意外更新的故障保护，不是访问控制（与 RAM 策略不同），不能防止在产品控制台直接改动实例，也不能替代数据备份与回退安排。

## 易错边界

- 以为“模板只改了别名或白名单”就不会有别的变更；用更改集核对本次提交的全部差异。
- 以为属性标“否”必然替换，或替换必然保留数据；官方两者都未承诺。
- 用暂不支持的 `Update:Replace` 做保护，或把资源栈策略当作访问控制与数据备份。
- 临时覆盖策略全量放开，等于在本次更新内放弃保护；覆盖范围按目标资源最小化。
- 更改集创建成功、模板能解析、策略已设置，都不证明变更可行或数据可回退。

## 官方资料

- [什么是更改集](https://help.aliyun.com/zh/ros/user-guide/change-set-management/)
- [查看更改集](https://help.aliyun.com/zh/ros/user-guide/view-a-change-set)
- [如何替换更新资源](https://help.aliyun.com/zh/ros/user-guide/perform-a-replacement-update-for-a-stack-resource)
- [资源栈策略](https://help.aliyun.com/zh/ros/user-guide/stack-policies)
- [UpdateStack - 更新资源栈](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-updatestack)
