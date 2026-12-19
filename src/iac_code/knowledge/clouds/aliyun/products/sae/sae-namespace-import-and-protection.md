# 存量 SAE 命名空间迁入栈管理与既有资源保护

本专题属于 [SAE 产品入口](knowledge://clouds/aliyun/products/sae/sae.md)，与[创建 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-create.md)、[复用与查询已有 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-reuse.md)、[SAE 命名空间查询刷新与迁移前运行态复核](knowledge://clouds/aliyun/products/sae/sae-namespace-query-refresh-and-runtime-check.md)互为补充。

## 何时采用

命名空间已在控制台创建并承载应用，希望改用 ROS 模板统一管理。存量对象较多时，先用[存量 SAE 命名空间批量盘点与迁入分流](knowledge://clouds/aliyun/products/sae/sae-namespace-bulk-inventory-and-migration.md)完成列表盘点与逐项分流；本页承接三选一与保护机制。三选一决定「是否接管、如何保护」，`DATASOURCE::SAE::Namespace` 只提供查询时点事实：迁入或替换前用数据源输出核对应用数与发布单状态时，刷新与重查时点按[SAE 命名空间查询刷新与迁移前运行态复核](knowledge://clouds/aliyun/products/sae/sae-namespace-query-refresh-and-runtime-check.md)执行。`ALIYUN::SAE::Namespace` 的官方定位是创建命名空间，不是接管已有 ID 的机制；存量资源纳管须在只读引用、资源导入、新建替换三条路径中选择。

## 三选一决策清单

- **只读引用**：不需要栈接管配置，只要标识、网络或应用数供下游引用时，声明 `DATASOURCE::SAE::Namespace`。数据源只查询、不创建、不接管生命周期，误删风险最低；查询方式见[复用与查询已有 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-reuse.md)。
- **导入纳管**：需要栈统一管理名称、描述等可更新属性，且已核实 ROS 支持导入该资源类型时，走 ROS 资源导入（与更改集结合）。导入模板必须为待导入资源设置 `DeletionPolicy`，官方建议 `Retain` 防误删；机制见下文。
- **新建替换**：必须更换命名空间 ID，或导入不支持、不可行时，用 `ALIYUN::SAE::Namespace` 新建。`NamespaceId` 必填且不允许更新，改 ID 不能靠栈更新原地完成；新建约束见[创建 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-create.md)。

选择依据：是否需要模板接管配置（否→只读）、目标资源类型是否经官方确认支持导入（是→可导入）、是否必须变更不可更新的 `NamespaceId`（是→只能替换）。未核实导入支持前，不要默认 `ALIYUN::SAE::Namespace` 可导入。

## 纳管机制：ROS 资源导入

依据[资源导入概览](https://help.aliyun.com/zh/ros/user-guide/overview-6)、[使用现有资源创建资源栈](https://help.aliyun.com/zh/ros/user-guide/create-a-stack-by-importing-an-existing-resource)与[将现有资源导入资源栈](https://help.aliyun.com/zh/ros/user-guide/import-an-existing-resource-to-a-stack)：

- **必须与更改集结合**：为已有资源栈补充导入（资源栈列表 > 目标栈操作列 > 导入资源），或用现有资源创建新资源栈（资源栈列表 > 资源导入）。两条路径都要在“识别资源”页输入待导入资源的标识符值，创建更改集并执行后完成导入。
- **模板硬性要求**：待导入资源必须设置 `DeletionPolicy` 属性，否则导入不成功；官方建议设置为 `Retain` 防止误删。模板还需包含该资源类型的必填属性（SAE 命名空间为 `NamespaceId`、`NamespaceName`）。
- **导入支持先核实**：部分资源类型不支持把同一资源导入多个资源栈；`ALIYUN::SAE::Namespace` 是否支持导入，先对照官方“支持偏差检测和资源导入的资源类型”列表（入口见[资源导入概览](https://help.aliyun.com/zh/ros/user-guide/overview-6)）或 `GetResourceType` 核实，未确认前不要承诺纳管。
- **标识符属性先核实**：按[获取待导入资源的标识符属性](https://help.aliyun.com/zh/ros/user-guide/obtain-a-resource-identifier-property-for-resource-import)，先调用 `GetResourceTypeTemplate` 取得类型模板，再用 `GetTemplateSummary` 查看 `ResourceIdentifierSummaries[].ResourceIdentifiers` 确定标识符属性，然后在“识别资源”页填入实际命名空间的对应值。`NamespaceId` 是命名空间唯一标识（也是创建资源唯一的 `Fn::GetAtt` 输出），预期作为识别值，但确切属性名以上述核实结果为准。
- **API 路径**：`CreateChangeSet` 且 `ChangeSetType` 为 `IMPORT`，在 `ResourcesToImport` 中给出 `LogicalResourceId`、`ResourceType` 与 `ResourceIdentifier`；`ResourceIdentifier` 是「标识符属性名→值」的 JSON 字符串，仅在指定 `ResourcesToImport` 时三者必填（[CreateChangeSet](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-createchangeset)）。用现有资源创建新栈也可基于 `TemplateScratchId`（资源纳管场景，仅导入类型变更集、仅创建新栈时有效）。
- **导入后验证**：官方建议对导入资源执行偏差检测，确认模板配置与实际配置一致。

`DeletionPolicy` 是资源块顶层属性，与 `Type`、`Properties` 平级，不能写进 `Properties`。最短局部片段（仅展示位置，非完整模板）：

```json
"ExistingNamespace": {
  "Type": "ALIYUN::SAE::Namespace",
  "DeletionPolicy": "Retain",
  "Properties": {
    "NamespaceId": "cn-hangzhou:demo",
    "NamespaceName": "生产环境"
  }
}
```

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

## 易错边界

- 用创建资源声明已有 ID 来“接管”：创建资源用于新建；存量纳管走资源导入或保持数据源只读。
- `DeletionPolicy` 写进 `Properties`：它是资源块顶层属性，写错位置不满足导入要求。
- 导入模板缺少 `DeletionPolicy`：官方明确导入不成功。
- 未核实导入支持与标识符属性就写参数：先走官方核实入口。
- 只开栈删除保护、未设资源级 `Retain`：栈更新把资源从模板移除时，资源仍可能被删除。
- 以为 `DeletionPolicy: Retain` 能冻结配置：它只管删除/移除行为，可更新属性仍随栈更新变化。
- 改模板中的 `NamespaceId` 后直接更新栈：不是原地更新，先完成应用数与网络核对，并确认旧资源有 `Retain` 保护。
- 据栈内旧查询输出的应用数或发布单状态批准导入、替换或删除：先按[SAE 命名空间查询刷新与迁移前运行态复核](knowledge://clouds/aliyun/products/sae/sae-namespace-query-refresh-and-runtime-check.md)刷新或重查核实。
- 误把 `AppCount`、`VpcId` 用在创建资源的 `Fn::GetAtt` 上：创建资源仅输出 `NamespaceId`。
