# 存量 SAE 命名空间迁入栈管理与既有资源保护

接管既有命名空间前，按[SAE 命名空间查询刷新与迁移前运行态复核](knowledge://clouds/aliyun/products/sae/sae-namespace-query-refresh-and-runtime-check.md)核对应用、网络和发布单。查询单个目标见[复用与查询已有 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-reuse.md)，多个目标见[存量 SAE 命名空间批量盘点](knowledge://clouds/aliyun/products/sae/sae-namespace-bulk-inventory-and-migration.md)。

## 导入或替换

先确认是否需要变更 `NamespaceId`。沿用原 ID 时先核实导入支持。

- **导入纳管**：保留标识并由栈管理名称、描述等可更新属性时，先核实 ROS 支持导入该资源类型，可行则走 ROS 资源导入（与更改集结合）。导入模板必须包含必填属性，并为待导入资源设置 `DeletionPolicy`，官方建议 `Retain` 防误删；操作路径、导入支持与标识符属性核实、API 参数见[ROS 导入 SAE 命名空间操作细节](knowledge://clouds/aliyun/products/sae/sae-namespace-ros-import-procedure.md)。
- **新建替换**：必须更换标识，或导入核实不支持、不可行时，用 `ALIYUN::SAE::Namespace` 新建。`NamespaceId` 必填且不允许更新，改 ID 不能靠栈更新原地完成；新建约束见[创建 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-create.md)。

## 查询与保护范围

`DATASOURCE::SAE::Namespace` 只提供查询时点事实：`AppCount`、`LastChangeOrderRunning`、`LastChangeOrderStatus`、`VpcId` 等输出可用于迁入或替换前核对，但不导入、不纳管、不提供删除保护，也不触发更改集。设置 `RefreshOptions: Always` 只让栈更新时重查，仍不改变只读性质。动作前如何刷新或重查见[SAE 命名空间查询刷新与迁移前运行态复核](knowledge://clouds/aliyun/products/sae/sae-namespace-query-refresh-and-runtime-check.md)。

## 资源与栈的保护措施

- **资源级 `DeletionPolicy: Retain`**：写在资源块顶层。从栈中移除该资源时保留命名空间本身（`Delete` 则连同删除）；删除整个资源栈时，`Retain` 的资源不论是否列入 `DeleteStack` 的 `RetainResources` 都会保留，`Delete` 的资源仅当列入 `RetainResources` 才保留。它不阻止栈更新修改可更新属性（如 `NamespaceName`、`NamespaceDescription`）。依据[资源（Resources）](https://help.aliyun.com/zh/ros/user-guide/resources)与[从资源栈中移除资源](https://help.aliyun.com/zh/ros/user-guide/remove-a-resource-from-a-stack)。
- **资源栈级删除保护**：防止整个资源栈被误删。创建资源栈时在“配置资源栈”区块设置删除保护，或对已有资源栈在“基本信息”打开删除保护开关；嵌套资源栈的删除保护跟随父资源栈，需要 `ros:SetDeletionProtection` 权限。依据[启用删除保护](https://help.aliyun.com/zh/ros/user-guide/enable-deletion-protection)。
- **更新期资源栈策略（可选）**：仅作用于资源栈更新过程，是防误更新的故障保护而非访问控制；设置策略后默认拒绝未显式允许的更新（含 `Update:Modify`、`Update:Delete`），更新受保护资源时可用仅本次生效的临时策略覆盖。依据[资源栈策略](https://help.aliyun.com/zh/ros/user-guide/stack-policies)。

## 改 NamespaceId 的后果与动手前检查

- `NamespaceId` 必填且**不允许更新**（[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sae-namespace#concept-2547422)）。更新栈时把模板中的 ID 换成新值，不是对存量命名空间原地改 ID，而是指向新建/替换路径：新 ID 对应一个全新命名空间，存量应用与 VPC 关联仍留在旧命名空间，模板不会自动迁移应用。
- 误把改 ID 当原地更新的典型后果：以为只是改标识，实际触发新建/替换；旧命名空间若因此被替换或移出模板、且未设 `Retain`，承载应用的存量资源会进入删除路径，应用环境面临中断风险。
- 命名空间承载应用并关联 VPC：控制台文档要求切换关联 VPC 前先删除当前 VPC 内全部应用（[管理命名空间](https://help.aliyun.com/zh/sae/manage-namespaces-2-0)），替换或改绑网络会波及存量应用与网络绑定。
- 动手前核对：用 `DATASOURCE::SAE::Namespace` 输出检查 `AppCount`、`VpcId`、`VpcName`、`VSwitchId`、`VSwitchName`、`SecurityGroupId`（[数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-sae-namespace)）。`AppCount` 不为 0 时先规划应用迁移或清理，再执行替换或网络变更。核对值要贴近动作时点：数据源默认 `RefreshOptions: Never`，栈更新不重查，栈内旧输出不能当作当前无应用或无运行中发布单的证据，刷新与重查见[SAE 命名空间查询刷新与迁移前运行态复核](knowledge://clouds/aliyun/products/sae/sae-namespace-query-refresh-and-runtime-check.md)。
- **换后复核**：更新后盘点或查询仍见旧目标时，不直接判替换失败；先按[SAE 命名空间换标识后盘点仍见旧目标的条件排查](knowledge://clouds/aliyun/products/sae/sae-namespace-old-target-after-id-change.md)区分旧快照、未真正换标识、保留结果与下游旧引用，未核实应用与网络影响前不删除旧目标。

## 导入模板检查

- `DeletionPolicy` 写进 `Properties`：它是资源块顶层属性，写错位置不满足导入要求。
- 导入模板缺少 `DeletionPolicy`：官方明确导入不成功。
