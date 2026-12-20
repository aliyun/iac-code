# 存量 SAE 配置项迁入栈管理与替换保护

本专题属于 [SAE 产品入口](knowledge://clouds/aliyun/products/sae/sae.md)，承接入口「存量配置项接管、改名或换命名空间」分支；三条路线与旧资源保护的常用判断以入口一处表述为准。本页保留官方边界、导入核实、替换保护与生效细节。新建字段、参数与输出读[SAE 命名空间配置项：选型与变更条件](knowledge://clouds/aliyun/products/sae/sae-configmap-selection-and-change.md)。

## 何时采用

配置项已在控制台或其他 IaC 渠道创建并被应用引用，需要改由 ROS 栈统一维护；迁移同时要改 `Name` 或换 `NamespaceId`；或需要导入核实、替换规划、旧配置保护与清理决策。

## 官方边界与替换路线

- [ALIYUN::SAE::ConfigMap 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sae-configmap) 核实：`Data`、`Description` 允许更新；`Name`、`NamespaceId` 不允许更新；返回值仅 `ConfigMapId` 与 `NamespaceId`；未提供导入支持说明。
- 原地更新只适用于已由栈管理或导入核实的资源；栈外存量未被接管前，不能声称栈更新已修改它。新值仍满足[配置项专题](knowledge://clouds/aliyun/products/sae/sae-configmap-selection-and-change.md)的必填与格式约束。
- 改名与换命名空间并存时合并为一次替换规划：在新名称、新命名空间创建配置项并接线，不要只改 Namespace 而漏建新配置项。官方资源页未给出替换语义，不推断「自动重建」或「必然失败」；执行前用[CreateChangeSet](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-createchangeset)预览替换、删除与下游引用影响（[资源（Resources）](https://help.aliyun.com/zh/ros/user-guide/resources)）。
- 资源定义未提供旧实例数据自动复制语义；新建或替换时由模板、参数或调用方提供新值，并逐项核对键值与描述。目标命名空间本身需要创建、替换或导入时，先回[SAE 产品入口](knowledge://clouds/aliyun/products/sae/sae.md)按 Namespace 分流。

## 迁入前导入核实

导入仅承接零取值差异的纳管。导入支持、多栈限制与标识符属性未核实前，保持栈外管理或转新建/替换，不生成导入更改集。

1. 先查[资源导入概览](https://help.aliyun.com/zh/ros/user-guide/overview-6)、[使用现有资源创建资源栈](https://help.aliyun.com/zh/ros/user-guide/create-a-stack-by-importing-an-existing-resource)、[将现有资源导入资源栈](https://help.aliyun.com/zh/ros/user-guide/import-an-existing-resource-to-a-stack)与[获取待导入资源的标识符属性](https://help.aliyun.com/zh/ros/user-guide/obtain-a-resource-identifier-property-for-resource-import)；仍需当前 schema 时用 `GetResourceType`（[官方 API 说明](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-getresourcetype)）。不要把 Namespace 的导入流程或标识符属性当作本类型依据。
2. 标识符未核实时，不默认 `ConfigMapId`、`Name` 或 `NamespaceId` 可作导入标识；`ConfigMapId` 只确认是官方下游输出。
3. 导入可行后，用 `CreateChangeSet` 且 `ChangeSetType` 为 `IMPORT`：模板含 `Data`、`Name`、`NamespaceId` 等必填属性与实际值，资源块顶层设置 `DeletionPolicy: Retain`；导入后按官方建议执行偏差检测。
4. 核实未通过或证据不足时，不宣称栈已纳管旧实例，不虚构 `DATASOURCE::SAE::ConfigMap`；同名新建与存量是否冲突未核实，不假设可并存或必然失败。字段未覆盖或出处冲突时，按[SAE 资源字段核对与查询入口](knowledge://clouds/aliyun/products/sae/schema-lookup.md)继续核实，仍不足则保留「未确认」。

## 替换前旧配置保护

- **核对应用引用**：逐个核对仍使用旧配置项的应用、名称、命名空间与实际内容。官方说明配置项可作为环境变量或挂载为配置文件，删除会影响引用应用，删除前先解除引用（[管理和使用配置项（K8s ConfigMap）](https://help.aliyun.com/zh/sae/manage-and-use-configuration-items-k8s-configmap)）。不要用 ROS 创建、导入或输出成功代替应用侧核对。
- **确认保留安排**：栈内旧资源配置 `DeletionPolicy: Retain` 后，从栈中移除或删除整栈时按保留策略处理；未设保留或旧资源本就在栈外时，另行明确保留决策。`Retain` 不冻结 `Data`、`Description`（[资源（Resources）](https://help.aliyun.com/zh/ros/user-guide/resources)、[从资源栈中移除资源](https://help.aliyun.com/zh/ros/user-guide/remove-a-resource-from-a-stack)）。
- **未核实不删除**：应用引用与保留安排未核实前，不删除旧配置项，也不把旧资源无保护移出模板。换命名空间时同时读[存量 SAE 命名空间迁入栈管理与既有资源保护](knowledge://clouds/aliyun/products/sae/sae-namespace-import-and-protection.md)。
- **数据迁移与切流**：新旧值由模板、参数或调用方显式提供，复制后逐项核对键值与描述；下游与应用确认使用新配置后，再决定是否清理旧配置，清理前重新核对引用。换命名空间后仍见旧目标，先读[SAE 命名空间换标识后盘点仍见旧目标的条件排查](knowledge://clouds/aliyun/products/sae/sae-namespace-old-target-after-id-change.md)。

## 下游接线与生效边界

- 新建或替换后，按[配置项专题](knowledge://clouds/aliyun/products/sae/sae-configmap-selection-and-change.md)的官方输出接线；下游以哪个属性接受逐项按目标资源定义核对，引用表达式与参数唯一来源见[SAE 命名空间参数绑定与输出引用核对](knowledge://clouds/aliyun/products/sae/sae-namespace-binding-and-outputs.md)。
- 栈创建、导入或更新成功只说明 ROS 操作结果；配置项需被应用引用为环境变量或挂载为配置文件方生效，官方要求修改后手动重新部署引用应用（[管理和使用配置项（K8s ConfigMap）](https://help.aliyun.com/zh/sae/manage-and-use-configuration-items-k8s-configmap)）。不宣称应用已加载新配置或旧配置已无引用。
