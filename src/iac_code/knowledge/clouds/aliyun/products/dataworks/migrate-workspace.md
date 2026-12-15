# 迁移既有 DataWorks 工作空间

返回[大数据开发治理平台 DataWorks 产品入口](knowledge://clouds/aliyun/products/dataworks/dataworks.md)。资源定义见[`ALIYUN::DataWorks::Project`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dataworks-project)；创建期字段约束见[创建 DataWorks 工作空间](knowledge://clouds/aliyun/products/dataworks/create-workspace.md)。

本页用于把已有 DataWorks 工作空间迁入 ROS 模板、把工作空间声明从旧模板迁到新模板，或评估是否由资源栈接管、更新与删除保护。核心结论：`ALIYUN::DataWorks::Project` 的语义是创建工作空间，不是接管既有空间；除 `Tags` 外其可写属性均不允许更新，更新栈不会对齐这些配置。先盘点比对配置，再决定引用复用、官方支持的产品侧对齐后回写还是新建，最后才考虑是否交给栈生命周期。

## 迁移前盘点与比对

先比对“既有空间实际配置、旧模板、新模板、当前资源栈归属”四者；旧模板迁新模板时，新旧模板都要与实际配置比对。现值从 DataWorks 控制台工作空间配置或官方查询接口获取，例如[GetProject](https://help.aliyun.com/zh/dataworks/developer-reference/api-dataworks-public-2024-05-18-getproject)；接口未覆盖的字段不要只凭旧模板推断。至少记录：

- 管理归属：账号、地域、物理标识，空间由当前栈创建管理还是由控制台、其他模板或外部流程管理；归属不明时按外部管理处理。同时记录是否已有导入记录、资源删除策略或栈删除保护。
- 不可更新配置：`ProjectIdentifier`、`ProjectName`、`ProjectDescription`、`ProjectMode`（`2` 简单 / `3` 标准）、`DisableDevelopment`、`IsAllowDownload`、`ResourceGroupId`。官方资源定义标注这些字段不允许更新，不能用更新栈对齐。
- 可更新配置：`Tags`。记录标签键值与数量（创建时最多 20 个），并核对当前 schema 的列表更新语义，不把“允许更新”推断为任意合并或原地编辑。
- 只读输出：工作空间 ID（`Id`/`ProjectId` 文档差异见创建专题）、`ProtectedMode`、`TablePrivacyMode`、`EnvTypes` 等创建返回属性（完整清单见创建专题）用于核对现状或下游引用，不是可写迁移开关；`ProtectedMode` 是工作空间保护模式的输出，不等于 ROS 栈删除保护或资源删除策略。
- 下游影响：哪些任务、资源、输出或外部系统引用该空间标识或 ID；新建或替换后是否需要改绑、迁移数据、成员与权限、引擎绑定与调度配置。Project 资源本身不自动完成这些业务迁移。

## 决策分支清单

先分清模板声明与物理资源：模板里已有 Project 声明不等于空间已存在。目标空间确实不存在时（包括旧模板从未部署、未上线草稿改交付模板，或旧模板已部署但本次新增空间），本次 Project 只是新建路径，按[创建 DataWorks 工作空间](knowledge://clouds/aliyun/products/dataworks/create-workspace.md)核对字段与条件即可，不需要导入或保护核实；空间已存在（无论由谁创建）才进入下列分支。

盘点比对完成后，先判定归属，再按配置差异分流；换栈、换模板或纳管是附加判断，不因配置一致而跳过。

1. **归属不明：按外部管理处理，默认仅引用。** 把外部已确认的标识或 ID 作为参数传入供下游引用，不在本栈声明创建型 Project；核实归属前不纳管。
2. **外部管理：保留外部生命周期，引用复用。** 配置一致或仅标签差异时，不为打标或对齐标签而创建 Project；除标签外配置不一致时，不尝试用更新栈对齐既有空间，可由空间管理方按下节的产品侧路径评估调整，本栈仍只引用。业务确需目标配置且由栈管理的空间时，经业务确认后用新标识新建，并承担任务、数据、权限等迁移成本；确需纳管既有空间时走下方核实清单。
3. **已属本栈且配置一致：维持现状。** 不可更新字段保持与创建时一致，迁移时不顺手改动。
4. **已属本栈且配置不一致：按差异字段分流。** 仅 `Tags` 差异时，先确认不可更新字段没有漂移，再按创建专题的 `Tags` 结构与更新标记核对当前 schema 的列表更新语义并审阅变更集；列表“允许更新”不等于键值原地编辑。除 `Tags` 外存在差异时，不承诺用栈更新原地改配，优先保留既有资源或经业务确认新建；若业务确需对齐且下节确认产品侧可调整，可改后重新盘点并回写模板。否则让模板回退到与实际配置一致以保留既有空间，或经业务确认接受新标识与任务、数据、权限的迁移成本后新建；不要为对齐配置盲目删除重建。
5. **需要换栈、换模板或统一纳管：不自动接管。** 无论配置是否一致，声明同一类型或复制模板不会把外部资源变成栈内资源；跨模板迁移涉及资源逻辑 ID 或栈归属变化时，先按 ROS 官方能力核实是否触发替换或需要导入。未核实前继续仅引用或保留既有资源。

## 产品侧对齐：ROS 不可更新不等于产品侧不可改

“允许更新=否”只约束栈更新。配置不一致时优先保留或经业务确认新建；若业务确需对齐，先确认产品侧能否调整，再决定回写模板、保留还是新建；依据[创建工作空间](https://help.aliyun.com/zh/dataworks/user-guide/create-a-workspace)、[配置工作空间](https://help.aliyun.com/zh/dataworks/user-guide/create-and-manage-workspaces/)与[工作空间模式升级](https://help.aliyun.com/zh/dataworks/user-guide/upgrade-a-workspace-from-the-basic-mode-to-the-standard-mode)：

- 工作空间名称（唯一标识）与 ID 创建后无法修改：`ProjectIdentifier` 不一致没有改名路径，只能保留既有空间或经业务确认新建。
- 显示名与描述可由空间管理员修改，对应 `ProjectName`、`ProjectDescription`；查询结果下载在产品侧是“允许下载Select结果”安全设置，语义对应 `IsAllowDownload`。这两类差异可先产品侧对齐再回写模板。
- 模式仅支持官方文档给出的简单→标准升级，不可逆；标准→简单无官方路径，按保留/新建处理。升级前按官方文档核对账号、新版数据开发等限制，不把摘录当作完整校验白名单。
- `DisableDevelopment` 的产品侧可改性、`ResourceGroupId` 与产品侧资源组概念的映射未在已核对资料中明确，不推断；先查当前产品文档与资源定义，未核实前停在保留/仅引用/新建分支。

回写边界：产品侧改配不会同步到模板；回写实际值会改动 ROS 不可更新字段，先用更改集确认不会替换或删除既有空间；若预览为替换/删除或无法确认，不执行，停在保留/仅引用/新建分支。下载管控、环境隔离与运行资源组的变化影响下游任务与权限，先经业务确认。

引用复用时下游按需区分 ID 语义：工作空间标识 `ProjectIdentifier` 与工作空间 ID 含义不同，按外部已确认的值传参，不要混用，也不要用本栈创建输出冒充外部空间的标识。工作空间 ID 输出名的文档差异见创建专题。

## 接管与删除保护：先核实再操作

把既有空间纳入栈管理，或依赖删除保护保留它之前，逐项核实下列 ROS 能力；能力存在不等于本资源类型适用：

- **导入支持范围。** 在[支持偏差检测和资源导入的资源类型](https://help.aliyun.com/zh/ros/user-guide/resource-types-that-support-drift-detection-and-resource-import)中确认 `ALIYUN::DataWorks::Project` 是否支持导入。当前官方支持列表未列 DataWorks 产品，也未列 `ALIYUN::DataWorks::Project`；这只说明当前列表未覆盖，不能假定可导入，也不把“未列出”当作永远不支持。
- **导入标识。** 按[获取待导入资源的标识符属性](https://help.aliyun.com/zh/ros/user-guide/obtain-a-resource-identifier-property-for-resource-import)，用 `GetResourceTypeTemplate` 与 `GetTemplateSummary` 查询 `ResourceIdentifierSummaries` 中的 `ResourceIdentifiers`，确认目标类型的导入标识属性；不把 `ProjectIdentifier`、显示名或 `Id` 随意互换。
- **导入更改集。** [资源导入概述](https://help.aliyun.com/zh/ros/user-guide/overview-6)与[将现有资源导入资源栈](https://help.aliyun.com/zh/ros/user-guide/import-an-existing-resource-to-a-stack)说明导入需结合更改集；[CreateChangeSet](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-createchangeset)使用 `ChangeSetType=IMPORT`。`ResourcesToImport` 可选；一旦指定，每项须提供 `LogicalResourceId`、与模板一致的 `ResourceType` 和 JSON 字符串键值映射形式的 `ResourceIdentifier`。模板需包含原有资源和待导入资源；待导入资源必须设置 `DeletionPolicy`；官方导入注意事项为防误删提示设为 `Retain`。执行前审阅变更集，确认不会替换或删除既有空间。
- **资源保留。** [`DeletionPolicy`](https://help.aliyun.com/zh/ros/user-guide/resources) 的已核实语义是删除资源栈或从栈移除资源时保留/删除资源本身，`Retain` 用于保留；不要把它等同更新或替换保护。[从资源栈中移除资源](https://help.aliyun.com/zh/ros/user-guide/remove-a-resource-from-a-stack)的保留路径是先将待移除资源设为 `DeletionPolicy: Retain`，再更新模板移除资源及相关输出。
- **栈删除保护。** [开启栈删除保护](https://help.aliyun.com/zh/ros/user-guide/enable-deletion-protection)是资源栈级开关，需要 `ros:SetDeletionProtection` 权限；嵌套栈随父栈，不能独立设置。它不等同资源级 `DeletionPolicy`，也不单独证明更新/替换保护。
- **栈策略。** [资源栈策略](https://help.aliyun.com/zh/ros/user-guide/stack-policies)仅在栈更新过程中作为故障保护，不提供 RAM 式访问控制。官方列出 `Update:Modify`、`Update:Delete`、`Update:*`；`Update:Replace` 为保留功能且目前暂不支持替换功能，不要预设可用。

## 保留既有资源的边界

- 不为对齐配置删除既有空间；配置不一致时优先引用复用，新建须经业务确认。仅引用时不让本栈删除外部空间，也不伪造本栈创建输出。
- 新建替代时，先经业务确认新标识与目标配置，再迁移下游引用和空间内业务配置；旧空间保留到切换、验证与回滚方案完成，不要因模板字段不可更新就默认删除旧空间。
- 引用复用不改变既有空间的生命周期；新建工作空间不等于完成业务迁移；导入成功不等于自动获得删除或替换保护。
- 任何接管、替换或删除动作前，用 ROS 更改集等官方预览能力确认是新增、修改、替换还是删除；未确认前不执行破坏性更新。
- 若导入支持、标识属性、变更集结果或保护能力无法核实，停在“外部管理 / 仅引用 / 保留既有资源”分支，不继续接管。

## 常见误判

- 把声明 Project 资源当作接管已有空间，或把写入既有标识当作纳管完成；反向误判是把未部署草稿中的 Project 声明当作既有资源而拒绝新建。
- 试图用更新栈对齐模式、开发角色、下载开关或资源组，失败后再盲目删除重建。
- 把 `ProtectedMode` 等只读输出当作可写属性去设置或对齐。
- 未核实类型支持就假设可以导入，或把栈删除保护当作资源级保护。
- 把 ROS 的“不允许更新”当作产品侧也不能调整，或以为产品侧改完配置模板会自动同步；标识不一致时试图改名而不是保留或新建。
