# 迁移既有 DataWorks 工作空间

返回[大数据开发治理平台 DataWorks 产品入口](knowledge://clouds/aliyun/products/dataworks/dataworks.md)。资源定义见[`ALIYUN::DataWorks::Project`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dataworks-project)；创建期字段约束见[创建 DataWorks 工作空间](knowledge://clouds/aliyun/products/dataworks/create-workspace.md)；创建结果不明或更新报错的阶段分流见[排查 DataWorks 工作空间创建与配置失败](knowledge://clouds/aliyun/products/dataworks/workspace-troubleshooting.md)。

本页用于把既有工作空间迁入 ROS、把声明从旧模板迁到新模板，或评估接管、更新与删除保护。核心结论：Project 的语义是创建工作空间，不是接管既有空间；除 `Tags` 外，可写属性均不允许栈更新。先盘点比对，再选择引用复用、产品侧对齐后回写、保留或新建；接管与删除保护必须另行核实。

入口的一次判定已可完成取舍；本页仅在需要盘点、接管、产品侧对齐或删除保护核实时读取。查询结果只用于核对现值，不替代 ROS 可写属性与官方允许更新标记。

## 迁移前盘点

模板中有 Project 声明不等于物理空间已存在；先确认实际资源、旧模板、新模板与栈归属。旧模板迁新模板时，新旧模板都要与实际配置比对。现值从 DataWorks 控制台工作空间列表按标识核对，或先用[ListProjects](https://help.aliyun.com/zh/dataworks/developer-reference/api-dataworks-public-2024-05-18-listprojects)按标识定位取得工作空间 ID、再用[GetProject](https://help.aliyun.com/zh/dataworks/developer-reference/api-dataworks-public-2024-05-18-getproject)取详情（详情接口按 ID 查询，不接受标识；取证顺序见[排查专题](knowledge://clouds/aliyun/products/dataworks/workspace-troubleshooting.md)）；接口未覆盖的字段不凭旧模板推断。至少记录：

- 管理归属：账号、地域、物理标识，以及空间由当前栈、控制台、其他模板还是外部流程管理；归属不明按外部管理处理。记录是否已有导入记录、`DeletionPolicy` 或栈删除保护。
- 不可更新配置：`ProjectIdentifier`、`ProjectName`、`ProjectDescription`、`ProjectMode`、`DisableDevelopment`、`IsAllowDownload`、`ResourceGroupId`。官方资源定义标注它们不能用栈更新对齐。
- 可更新配置：`Tags`。创建时最多 20 个标签，记录键值与数量；“允许更新”不等于任意合并或原地编辑，增补、改值、改键与删除的判定见[标签变更判定](knowledge://clouds/aliyun/products/dataworks/create-workspace.md#标签变更判定)。
- 只读输出：工作空间 ID、`ProtectedMode`、`TablePrivacyMode`、`EnvTypes` 等（完整清单见创建专题）用于核对现状或下游引用，不是迁移开关。`ProtectedMode` 不等于 ROS 栈删除保护或资源删除策略。
- 下游影响：引用该空间标识或 ID 的任务、资源、输出与外部系统；新建或替换后是否要改绑、迁移数据、成员权限、引擎绑定与调度配置。Project 不自动完成这些业务迁移。

## 决策分支

1. **空间确实不存在**：包括旧模板从未部署、未上线草稿改交付模板，或旧模板已部署但本次新增空间。按[创建专题](knowledge://clouds/aliyun/products/dataworks/create-workspace.md)核对字段与条件，不需要导入或保护核实。
2. **归属不明或外部管理**：默认仅引用外部已确认的标识或 ID，不在本栈声明创建型 Project，也不纳管。配置一致或仅标签差异时，不为对齐而创建或接管；除标签外不一致时，不由本栈更新既有空间，可请空间管理方按产品侧能力评估。确需栈管理时先走接管核实，业务确需新配置时经确认后新建。
3. **已属本栈且配置一致**：维持现状，迁移时不顺手改动不可更新字段。
4. **已属本栈且仅 `Tags` 差异**：先确认不可更新字段没有漂移，再按[标签变更判定](knowledge://clouds/aliyun/products/dataworks/create-workspace.md#标签变更判定)核对完整期望列表并审阅更改集；不把列表更新当作键值原地编辑。
5. **已属本栈且除 `Tags` 外有差异**：不承诺栈更新原地改配。优先保留既有资源或仅引用；业务确需对齐且产品侧可改时，先改配置、重新盘点并回写模板；否则回退模板到实际值，或经业务确认接受新标识与迁移成本后新建。不为对齐配置盲目删除重建。
6. **换栈、换模板或统一纳管**：声明同一类型或复制模板不会把外部资源变成栈内资源。涉及逻辑 ID 或栈归属变化时，先核实是否触发替换或需要导入；未核实前继续仅引用或保留。

引用复用时区分 `ProjectIdentifier` 与工作空间 ID 的语义，按外部已确认的值传参，不用本栈创建输出冒充外部空间标识；输出名文档差异见创建专题。

## 产品侧对齐边界

ROS“不允许更新”只约束栈更新，不等于产品侧不能调整。若业务确需对齐，先查产品侧能力，再决定回写模板、保留还是新建；依据[创建工作空间](https://help.aliyun.com/zh/dataworks/user-guide/create-a-workspace)、[配置工作空间](https://help.aliyun.com/zh/dataworks/user-guide/create-and-manage-workspaces/)与[工作空间模式升级](https://help.aliyun.com/zh/dataworks/user-guide/upgrade-a-workspace-from-the-basic-mode-to-the-standard-mode)：

- 唯一标识 `ProjectIdentifier` 与工作空间 ID 创建后无法修改；标识不一致只能保留既有空间或经业务确认新建，不要尝试改名。
- 显示名、描述与“允许下载Select结果”可由空间管理员修改，分别对应 `ProjectName`、`ProjectDescription`、`IsAllowDownload`；可先产品侧对齐再回写模板。
- 工作空间模式仅官方文档给出简单模式升级到标准模式的路径且不可逆；标准降简单无官方路径。升级限制以官方文档为准，不把摘录当完整校验白名单。
- `DisableDevelopment` 的产品侧可改性、`ResourceGroupId` 与产品侧资源组概念的映射未核实；未核实前停在保留、仅引用或新建分支。

产品侧改配不会自动同步模板。回写会改动 ROS 不可更新字段，先用更改集确认不会替换或删除既有空间；预览为替换/删除或无法确认时不执行。下载管控、环境隔离与运行资源组变化会影响任务和权限，先经业务确认。

## 接管与删除保护：先核实

把既有空间纳入栈管理或依赖保护保留它之前，逐项核实 ROS 能力；能力存在不等于本资源类型适用：

- 在[支持偏差检测和资源导入的资源类型](https://help.aliyun.com/zh/ros/user-guide/resource-types-that-support-drift-detection-and-resource-import)确认 `ALIYUN::DataWorks::Project` 是否支持导入。当前官方支持列表未列该类型，只能说明未覆盖，不能假定可导入或永远不支持。
- 按[获取待导入资源的标识符属性](https://help.aliyun.com/zh/ros/user-guide/obtain-a-resource-identifier-property-for-resource-import)，用 `GetResourceTypeTemplate` 与 `GetTemplateSummary` 查询 `ResourceIdentifierSummaries` 中的 `ResourceIdentifiers`；不把 `ProjectIdentifier`、显示名或 `Id` 随意互换。
- 导入需结合更改集，见[资源导入概述](https://help.aliyun.com/zh/ros/user-guide/overview-6)与[将现有资源导入资源栈](https://help.aliyun.com/zh/ros/user-guide/import-an-existing-resource-to-a-stack)；`CreateChangeSet` 使用 `ChangeSetType=IMPORT`。`ResourcesToImport` 可选，一旦指定，每项提供 `LogicalResourceId`、与模板一致的 `ResourceType` 和 JSON 字符串键值映射形式的 `ResourceIdentifier`。模板包含原有与待导入资源，待导入资源须设置 `DeletionPolicy`；官方建议为防误删设为 `Retain`。执行前审阅[CreateChangeSet](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-createchangeset)与变更结果。
- [`DeletionPolicy`](https://help.aliyun.com/zh/ros/user-guide/resources) 的 `Retain` 用于删除栈或从栈移除资源时保留资源本身，不等于更新或替换保护；从栈移除资源时先设 `DeletionPolicy: Retain`，再更新模板移除资源及相关输出，路径见[官方说明](https://help.aliyun.com/zh/ros/user-guide/remove-a-resource-from-a-stack)。
- [栈删除保护](https://help.aliyun.com/zh/ros/user-guide/enable-deletion-protection)是栈级开关，需要 `ros:SetDeletionProtection` 权限；嵌套栈随父栈，不等同资源级 `DeletionPolicy`。[资源栈策略](https://help.aliyun.com/zh/ros/user-guide/stack-policies)只是更新过程中的故障保护，常见动作含 `Update:Modify`、`Update:Delete`、`Update:*`；`Update:Replace` 当前为保留功能，不预设可用。

## 保留既有资源

不为对齐配置删除既有空间；新建替代须经业务确认，并先迁移下游引用与空间内业务配置，旧空间保留到切换、验证与回滚完成。仅引用不改变外部空间生命周期；新建不等于业务迁移完成；导入成功不等于自动获得删除或替换保护。接管、替换或删除前用 ROS 更改集确认动作；导入支持、标识、变更结果或保护能力无法核实时，停在仅引用或保留分支。

## 常见误判

- 把声明 Project 当作接管既有空间，或把未部署草稿中的声明当作既有资源而拒绝新建。
- 试图用更新栈对齐模式、开发角色、下载开关或资源组，失败后盲目删除重建。
- 把 `ProtectedMode` 等只读输出写入 `Properties`，或把输出当作删除保护。
- 未核实导入支持就纳管，或混淆栈删除保护、`DeletionPolicy` 与产品侧保护模式。
- 把 ROS 不可更新当作产品侧不可改，或以为产品侧改完模板会自动同步；标识不一致时试图改名而不是保留或新建。
