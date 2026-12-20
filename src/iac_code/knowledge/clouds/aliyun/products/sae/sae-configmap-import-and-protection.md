# 存量 SAE 配置项迁入栈管理与替换保护

本专题属于 [SAE 产品入口](knowledge://clouds/aliyun/products/sae/sae.md)，只承接入口「既有配置项要由 ROS 栈接管，或迁移同时要改名、换命名空间」的分支。新建选型、必填字段、命名约束、参数接线与输出列表先读[SAE 命名空间配置项：选型与变更条件](knowledge://clouds/aliyun/products/sae/sae-configmap-selection-and-change.md)；本页不重复创建示例，只处理迁入核实、替换规划与旧资源保护。

## 何时采用

- 配置项已在控制台或其他 IaC 渠道创建，应用通过环境变量或配置文件挂载引用，需要改由 ROS 栈统一维护。
- 迁移同时要改 `Name` 或换 `NamespaceId`，或已由栈管理的配置项要改这两项。
- 已由栈管理且仅改 `Data` 键值或 `Description` 描述时，先按[SAE 命名空间配置项：选型与变更条件](knowledge://clouds/aliyun/products/sae/sae-configmap-selection-and-change.md)的可更新属性走栈内原地更新；未纳管存量先做导入核实。

## 官方更新边界

依据 [ALIYUN::SAE::ConfigMap 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sae-configmap)：

- `Data`、`Description` 允许更新。
- `Name`、`NamespaceId` 不允许更新。
- `Fn::GetAtt` 只列出 `ConfigMapId` 与 `NamespaceId`。

该资源页未提供 `ALIYUN::SAE::ConfigMap` 的导入支持说明，也未列出导入标识符属性；本页不把导入能力写成已支持或已排除，统一标为「未核实」，并保留下文核对入口。

## 迁移诉求分流

| 诉求 | 判定 | 路线 |
|---|---|---|
| 只改键值或描述 | `Data`、`Description` 允许更新 | 保持 `Name`、`NamespaceId` 不变，栈内原地更新；新值仍满足 `Data` JSON 键值格式与 `Description` 无空格、不超过 255 字符约束。前提是该实例已由栈管理或导入核实完成；栈外存量资源未完成接管前，不能声称栈更新已修改它。 |
| 要改名 | `Name` 不允许更新 | 不能原地完成；按新建或替换规划，先保护旧配置项并核对应用引用，再用新资源输出接线。 |
| 要换命名空间 | `NamespaceId` 不允许更新 | 不能原地完成；在目标命名空间新建或替换，先核对旧引用与目标命名空间，再接线。 |
| 既改名又换命名空间 | 两个标识相关属性都不可更新 | 合并为一次新建或替换规划，用更改集预览影响，不拆成多次「原地更新」尝试。 |

导入用于零取值变化的纳管；改名或换命名空间的差异不能靠导入消化，只能按新建或替换规划。`Name` 与 `NamespaceId` 变化不是栈内原地更新。官方摘录未给出具体替换语义，未确认前不写成「自动重建」或「必然失败」；执行前用更改集预览替换、删除与下游引用影响（[CreateChangeSet](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-createchangeset)、[资源（Resources）](https://help.aliyun.com/zh/ros/user-guide/resources)）。目标命名空间本身需要创建、替换或导入时，先回[SAE 产品入口](knowledge://clouds/aliyun/products/sae/sae.md)按 Namespace 分流，再处理本配置项。

## 迁入前导入核实

控制台已创建且应用可能正在引用的配置项，要改由 ROS 栈维护时，先核实导入，而不是直接用创建资源冒充接管。

1. 先回到 [ALIYUN::SAE::ConfigMap 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sae-configmap)：当前官方页未提供导入支持说明，「是否可导入」仍未核实；[SAE 资源字段核对与查询入口](knowledge://clouds/aliyun/products/sae/schema-lookup.md)是统一核对入口。
2. 按[资源导入概览](https://help.aliyun.com/zh/ros/user-guide/overview-6)核实目标类型是否在支持偏差检测和资源导入的范围内，并核对是否允许同一资源导入多个资源栈；操作路径见[使用现有资源创建资源栈](https://help.aliyun.com/zh/ros/user-guide/create-a-stack-by-importing-an-existing-resource)与[将现有资源导入资源栈](https://help.aliyun.com/zh/ros/user-guide/import-an-existing-resource-to-a-stack)。标识符属性另按[获取待导入资源的标识符属性](https://help.aliyun.com/zh/ros/user-guide/obtain-a-resource-identifier-property-for-resource-import)核实。仍需当前 schema 时用 `GetResourceType`（[官方 API 说明](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-getresourcetype)）。不要把 Namespace 的导入流程或其标识符属性当作本类型的导入依据。
3. `ConfigMapId` 是官方列出的返回值，可用于下游引用；但它是否同时是导入标识符属性，必须以导入核实结果为准。`Name`、`NamespaceId` 也不能默认当作导入标识符。
4. 导入核实为可行后，才走 `CreateChangeSet` 且 `ChangeSetType` 为 `IMPORT` 的导入路径；模板包含 `Data`、`Name`、`NamespaceId` 等必填属性与实际值，资源块顶层设置 `DeletionPolicy: Retain`（[CreateChangeSet](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-createchangeset)、[资源（Resources）](https://help.aliyun.com/zh/ros/user-guide/resources)）。`DeletionPolicy` 与 `Type`、`Properties` 平级，不能写进 `Properties`；导入后按官方建议执行偏差检测，确认模板取值与实际配置一致。
5. 导入支持或标识符属性未核实前：不新建同名 `ALIYUN::SAE::ConfigMap` 冒充接管，不宣称栈已纳管旧实例，也不虚构 `DATASOURCE::SAE::ConfigMap`。可先保持栈外管理，或转入下文新建或替换规划。同名新建与存量实例是否冲突，官方摘录未覆盖，未核实前不假设可并存或必然失败。

## 替换前旧配置保护

改名、换命名空间或导入不可行时，都先做旧资源保护，再执行新建或替换。

- **核对应用引用**：逐个核对仍在使用旧配置项的应用，确认引用的配置项名称、所在命名空间和实际配置内容。官方说明配置项可作为应用环境变量或挂载为配置文件，删除会影响引用该配置项的应用，删除前先解除应用引用（[管理和使用配置项（K8s ConfigMap）](https://help.aliyun.com/zh/sae/manage-and-use-configuration-items-k8s-configmap)）。应用是否已引用、已挂载或已加载配置不在 ROS 资源定义内；不要用 ROS 创建、导入或输出成功代替应用侧核对。
- **确认保留安排**：栈内旧资源配置 `DeletionPolicy: Retain` 后，从栈中移除或删除整栈时按保留策略处理；未设保留或旧资源本就在栈外时，必须另行明确保留决策。`Retain` 不冻结 `Data`、`Description` 等可更新属性（[资源（Resources）](https://help.aliyun.com/zh/ros/user-guide/resources)、[从资源栈中移除资源](https://help.aliyun.com/zh/ros/user-guide/remove-a-resource-from-a-stack)）。
- **未核实不删除**：应用引用与保留安排未核实前，不删除旧配置项，也不把旧资源无保护地移出模板。换命名空间时同时读[存量 SAE 命名空间迁入栈管理与既有资源保护](knowledge://clouds/aliyun/products/sae/sae-namespace-import-and-protection.md)，先处理命名空间自身的接管、替换与应用影响。
- **数据迁移需显式安排**：资源定义未提供把旧实例数据自动复制到新实例的迁移语义。新建或替换时由模板、参数或调用方提供新值；复制后仍逐项核对键值与描述。
- **切流后复核**：下游与应用确认使用新配置后，再决定是否清理旧配置；清理前重新核对引用。换命名空间后若盘点、查询或下游引用仍指向旧目标，先按[SAE 命名空间换标识后盘点仍见旧目标的条件排查](knowledge://clouds/aliyun/products/sae/sae-namespace-old-target-after-id-change.md)区分旧快照、保留结果与下游旧引用。

## 下游接线与生效边界

- 新建或替换后的 `ALIYUN::SAE::ConfigMap` 用 `Fn::GetAtt` 返回 `ConfigMapId` 与 `NamespaceId`：`ConfigMapId` 用于标识新配置项实例，`NamespaceId` 用于确认归属命名空间。下游资源是否接受该 ID、以哪个属性接受，逐项按目标资源定义核对，不把 `Name`、输入参数或资源逻辑 ID 当返回值。
- 引用表达式、参数唯一来源与输出属性核对方法见[SAE 命名空间参数绑定与输出引用核对](knowledge://clouds/aliyun/products/sae/sae-namespace-binding-and-outputs.md)。导入路径的标识符属性与本页输出引用分开核实。
- 栈创建、导入或更新成功只说明 ROS 操作结果；不宣称应用已加载新配置，也不宣称旧配置已无引用。配置项需被应用引用为环境变量或挂载为配置文件方生效，官方要求修改后手动重新部署引用该配置项的应用（[管理和使用配置项（K8s ConfigMap）](https://help.aliyun.com/zh/sae/manage-and-use-configuration-items-k8s-configmap)）。
- 字段冲突、官方页面更新或导入说明出现时，按[SAE 资源字段核对与查询入口](knowledge://clouds/aliyun/products/sae/schema-lookup.md)继续核实；仍不足则保留「未确认」。

## 易错边界

- 把 `Name`、`NamespaceId` 的变化当作原地更新，直接改模板后执行栈更新。
- 官方页未给导入支持说明，却写成「ConfigMap 已支持导入」或「不支持导入」。
- 用新建同名资源冒充导入接管，或把查询、创建成功当作旧实例已纳管。
- 把 `ConfigMapId` 输出名直接当导入标识符属性，未走导入核实。
- 未核对应用引用与保留安排就删除旧配置项，或把 `Retain` 当成配置内容冻结。
- 换命名空间时只处理 Namespace，漏建新命名空间内的 ConfigMap，或未更新下游实际取值。
- 用 `Name`、`Data`、输入参数或模板逻辑 ID 替代官方输出 `ConfigMapId`、`NamespaceId`。
- 把 ROS 资源状态当应用加载状态，宣称新配置已生效。
- 把 Namespace 迁移、旧命名空间排查或 Secret 的导入与包裹格式直接套用到 ConfigMap；类型不同时先回字段核对入口。

本页更新边界、输出列表与「导入支持未核实」已对照 [ALIYUN::SAE::ConfigMap 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sae-configmap)；导入流程、更改集与删除策略依据上述 ROS 官方文档。应用引用与加载边界以 SAE 官方文档为准，未核实处不推断。
