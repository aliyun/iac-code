# 存量 SAE 命名空间迁入栈管理与既有资源保护

本专题属于 [SAE 产品入口](knowledge://clouds/aliyun/products/sae/sae.md)，只承接入口“需要 ROS 栈接管配置”的分支；不接管配置的只读查询已在入口转入[复用与查询已有 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-reuse.md)或[存量 SAE 命名空间批量盘点](knowledge://clouds/aliyun/products/sae/sae-namespace-bulk-inventory-and-migration.md)。本页细化导入纳管、新建替换、保护与动作前检查，并与[SAE 命名空间查询刷新与迁移前运行态复核](knowledge://clouds/aliyun/products/sae/sae-namespace-query-refresh-and-runtime-check.md)配套。

## 何时采用

命名空间已在控制台创建并承载应用，且入口已判定需要 ROS 栈接管配置。需要先定位多个目标时，读[存量 SAE 命名空间批量盘点](knowledge://clouds/aliyun/products/sae/sae-namespace-bulk-inventory-and-migration.md)；需要单项事实时，读[复用与查询已有 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-reuse.md)。本页不处理只读查询分支；`DATASOURCE::SAE::Namespace` 只提供查询时点事实，迁入或替换前核对应用数与发布单状态的刷新与重查时点见[SAE 命名空间查询刷新与迁移前运行态复核](knowledge://clouds/aliyun/products/sae/sae-namespace-query-refresh-and-runtime-check.md)。`ALIYUN::SAE::Namespace` 的官方定位是创建命名空间，不是接管已有 ID 的机制。

## 接管配置后的导入或替换

入口已完成「是否接管配置、是否必须更换 `NamespaceId`」的单点分流；本页不重复该判断，只执行导入支持核实与导入、替换细节。未核实导入支持前，不要默认该类型可导入；核实不可行即转新建替换。

- **导入纳管**：入口判定无需更换标识、且需要栈统一管理名称、描述等可更新属性时，先核实 ROS 支持导入该资源类型，可行则走 ROS 资源导入（与更改集结合）。导入模板必须包含必填属性，并为待导入资源设置 `DeletionPolicy`，官方建议 `Retain` 防误删；操作路径、导入支持与标识符属性核实、API 参数见[ROS 导入 SAE 命名空间操作细节](knowledge://clouds/aliyun/products/sae/sae-namespace-ros-import-procedure.md)。
- **新建替换**：入口判定必须更换标识，或导入核实不支持、不可行时，用 `ALIYUN::SAE::Namespace` 新建。`NamespaceId` 必填且不允许更新，改 ID 不能靠栈更新原地完成；新建约束见[创建 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-create.md)。

## 查询不是纳管或保护

`DATASOURCE::SAE::Namespace` 只提供查询时点事实：`AppCount`、`LastChangeOrderRunning`、`LastChangeOrderStatus`、`VpcId` 等输出可用于迁入或替换前核对，但不导入、不纳管、不提供删除保护，也不触发更改集。设置 `RefreshOptions: Always` 只让栈更新时重查，仍不改变只读性质。动作前如何刷新或重查见[SAE 命名空间查询刷新与迁移前运行态复核](knowledge://clouds/aliyun/products/sae/sae-namespace-query-refresh-and-runtime-check.md)。

## 既有资源保护：资源级与栈级两层

- **资源级 `DeletionPolicy: Retain`**：写在资源块顶层。从栈中移除该资源时保留命名空间本身（`Delete` 则连同删除）；删除整个资源栈时，`Retain` 的资源不论是否列入 `DeleteStack` 的 `RetainResources` 都会保留，`Delete` 的资源仅当列入 `RetainResources` 才保留。它不阻止栈更新修改可更新属性（如 `NamespaceName`、`NamespaceDescription`）。依据[资源（Resources）](https://help.aliyun.com/zh/ros/user-guide/resources)与[从资源栈中移除资源](https://help.aliyun.com/zh/ros/user-guide/remove-a-resource-from-a-stack)。
- **资源栈级删除保护**：防止整个资源栈被误删。创建资源栈时在“配置资源栈”区块设置删除保护，或对已有资源栈在“基本信息”打开删除保护开关；嵌套资源栈的删除保护跟随父资源栈，需要 `ros:SetDeletionProtection` 权限。依据[启用删除保护](https://help.aliyun.com/zh/ros/user-guide/enable-deletion-protection)。
- **更新期资源栈策略（可选）**：仅作用于资源栈更新过程，是防误更新的故障保护而非访问控制；设置策略后默认拒绝未显式允许的更新（含 `Update:Modify`、`Update:Delete`），更新受保护资源时可用仅本次生效的临时策略覆盖。依据[资源栈策略](https://help.aliyun.com/zh/ros/user-guide/stack-policies)。
- 三层互补：栈删除保护拦“误删整栈”，`DeletionPolicy: Retain` 拦“删栈或把资源从模板移除时连带删除资源”，资源栈策略拦“更新过程中的非预期修改”。承载应用的既有命名空间建议按需组合启用。

## 改 NamespaceId 的后果与动手前检查

- `NamespaceId` 必填且**不允许更新**（[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sae-namespace#concept-2547422)）。更新栈时把模板中的 ID 换成新值，不是对存量命名空间原地改 ID，而是指向新建/替换路径：新 ID 对应一个全新命名空间，存量应用与 VPC 关联仍留在旧命名空间，模板不会自动迁移应用。
- 误把改 ID 当原地更新的典型后果：以为只是改标识，实际触发新建/替换；旧命名空间若因此被替换或移出模板、且未设 `Retain`，承载应用的存量资源会进入删除路径，应用环境面临中断风险。
- 命名空间承载应用并关联 VPC：控制台文档要求切换关联 VPC 前先删除当前 VPC 内全部应用（[管理命名空间](https://help.aliyun.com/zh/sae/manage-namespaces-2-0)），替换或改绑网络会波及存量应用与网络绑定。
- 动手前核对：用 `DATASOURCE::SAE::Namespace` 输出检查 `AppCount`、`VpcId`、`VpcName`、`VSwitchId`、`VSwitchName`、`SecurityGroupId`（[数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-sae-namespace)）。`AppCount` 不为 0 时先规划应用迁移或清理，再执行替换或网络变更。核对值要贴近动作时点：数据源默认 `RefreshOptions: Never`，栈更新不重查，栈内旧输出不能当作当前无应用或无运行中发布单的证据，刷新与重查见[SAE 命名空间查询刷新与迁移前运行态复核](knowledge://clouds/aliyun/products/sae/sae-namespace-query-refresh-and-runtime-check.md)。
- **换后复核**：更新后盘点或查询仍见旧目标时，不直接判替换失败；先按[SAE 命名空间换标识后盘点仍见旧目标的条件排查](knowledge://clouds/aliyun/products/sae/sae-namespace-old-target-after-id-change.md)区分旧快照、未真正换标识、保留结果与下游旧引用，未核实应用与网络影响前不删除旧目标。

## 易错边界

- 用创建资源声明已有 ID 来“接管”：创建资源用于新建；存量纳管走资源导入或保持数据源只读。
- 把 `DATASOURCE::SAE::Namespace` 查询成功、`AppCount` 或发布单状态当作纳管、导入或删除保护结果。
- `DeletionPolicy` 写进 `Properties`：它是资源块顶层属性，写错位置不满足导入要求。
- 导入模板缺少 `DeletionPolicy`：官方明确导入不成功。
- 未核实导入支持与标识符属性就执行导入：先读[ROS 导入 SAE 命名空间操作细节](knowledge://clouds/aliyun/products/sae/sae-namespace-ros-import-procedure.md)核实。
- 只开栈删除保护、未设资源级 `Retain`：栈更新把资源从模板移除时，资源仍可能被删除。
- 以为 `DeletionPolicy: Retain` 能冻结配置：它只管删除/移除行为，可更新属性仍随栈更新变化。
- 改模板中的 `NamespaceId` 后直接更新栈：不是原地更新，先完成应用数与网络核对，并确认旧资源有 `Retain` 保护。
- 据栈内旧查询输出的应用数或发布单状态批准导入、替换或删除：先按[SAE 命名空间查询刷新与迁移前运行态复核](knowledge://clouds/aliyun/products/sae/sae-namespace-query-refresh-and-runtime-check.md)刷新或重查核实。
- 误把 `AppCount`、`VpcId` 用在创建资源的 `Fn::GetAtt` 上：创建资源仅输出 `NamespaceId`。
