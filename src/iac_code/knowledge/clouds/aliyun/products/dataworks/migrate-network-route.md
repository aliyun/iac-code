# 迁移既有 DataWorks 网络路由

资源定义见[`ALIYUN::DataWorks::Route`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dataworks-route)。新建见[创建 DataWorks 网络路由](knowledge://clouds/aliyun/products/dataworks/create-network-route.md)，栈更新失败见[排查 DataWorks 网络路由变更失败](knowledge://clouds/aliyun/products/dataworks/network-route-update-troubleshooting.md)。

复用 `NetworkId` 只确定新路由所属网络。复制声明或换栈前核实归属和导入能力。

## 何时先做迁移判定

- 目标路由可能已存在，或旧模板已部署、需要换栈/换模板/移动逻辑 ID 时，先做本页判定，不要直接把创建型声明当作接管。
- 调用方明确由栈新建或配置路由、未要求纳管既有路由时，本页不适用，按入口专题取用直接走创建专题；不因产品侧可能已有同类路由而改用仅引用、补写归属或拒绝创建。
- 旧草稿从未部署、目标路由确实不存在时，走[创建专题](knowledge://clouds/aliyun/products/dataworks/create-network-route.md)；复用已有网络资源只是传入已确认的 `NetworkId`，不产生对旧路由的纳管。
- 仅需要普通 VPC 路由表或路由条目时本页不适用，改用对应网络产品的 ROS 类型并查询其官方定义。

## 迁移前盘点：归属核对项

模板中有 Route 声明、参数或输出名，都不能证明物理路由已存在；创建型声明也不等于接管。先确认实际路由、旧模板、新模板与栈归属；旧模板迁新模板时，新旧模板都要与实际配置比对。向路由管理方取得已确认现值，至少逐项核对：

- **目标路由是否已存在**：区分“旧模板从未部署 / 未上线草稿”与“路由已在产品侧存在”，以已确认的路由标识与当前配置为准，不要用网络标识替代路由标识。`RouteId`、`ResourceId`、`NetworkId` 的语义差异见创建专题。
- **管理归属**：路由由当前栈、其他栈/模板、控制台还是外部流程创建维护；记录账号、地域与物理标识。归属不明按外部管理处理。换栈、换模板或复制声明不会把外部路由变成栈内资源。
- **网络归属 `NetworkId`**：实际所属网络资源 ID 与模板拟传入值是否一致。它是 integer 的网络资源 ID，不是 `RouteId`、`ResourceId`、工作空间 ID 或资源组 ID；网络资源应已存在且 ID 已确认。
- **资源组归属 `DwResourceGroupId`**：实际所属资源组与模板拟传入值是否一致，包含创建时未填写与显式取值的差异。它是可选 string，创建时未填写也按不可更新处理，不能事后补写或改绑；模板未写该字段不等于已核实默认资源组归属，需向管理方确认。
- **目的地址段 `DestinationCidr`**：现值与期望值是否匹配网络设计，模板引用是否真正承载 CIDR 取值。只有已属本栈且归属一致时，才把该差异按普通更新候选处理。
- **下游影响**：引用该路由或网络标识的资源、输出与外部系统；新建替代会产生新 `RouteId`，下游须改绑，可能影响流量路径。Route 不自动完成这些业务迁移。

通过栈记录、创建结果、管理方或控制台核实现值。查询接口见[DataWorks 官方文档](https://help.aliyun.com/zh/dataworks/)，`GetResourceType` 只提供 schema。无法确认现值或归属时按外部管理处理。

## 决策分支

1. **目标路由确实不存在**：包括旧模板从未部署、未上线草稿改交付模板，或已部署栈本次新增路由。按[创建专题](knowledge://clouds/aliyun/products/dataworks/create-network-route.md)核对必填属性、参数类型、引用绑定与输出；复用已有网络资源 ID 也属新建路由，不是纳管旧路由，无需迁移盘点。
2. **已存在但归属不明或外部管理**：默认保留栈外，下游仅引用已确认的路由或网络标识，不在本栈声明创建型 Route 来“接管”；即使 `NetworkId`、`DwResourceGroupId` 与现值完全一致也不纳管。不承诺导入或改绑；业务确需新配置时，经确认接受新 `RouteId`、切换与回滚成本后按新建路径处理，新建不等于旧路由迁移完成。
3. **已属本栈且配置一致**：维持现状，迁移模板时不顺手改动不可更新归属。
4. **已属本栈且仅 `DestinationCidr` 差异**：唯一可按更新处理的字段；先核对取值绑定与网络设计，再审阅变更集；更新失败转[变更失败排查](knowledge://clouds/aliyun/products/dataworks/network-route-update-troubleshooting.md)。
5. **已属本栈且 `NetworkId` 或 `DwResourceGroupId` 差异**（含创建时未填、事后补写）：两者均不允许更新，不得靠更新栈对齐归属，也不为绕过限制盲目删除重建或反复改模板硬试。优先保留既有路由或仅引用，可回退模板到实际归属；业务确需不同归属时，由网络/资源管理方确认产品侧能力，未核实前不承诺改绑可行，经确认接受新路由与迁移成本后才新建并迁移下游。
6. **换栈、改逻辑 ID 或统一纳管**：复制声明或同一 ROS 类型不会把外部路由变成本栈资源。涉及逻辑 ID 或栈归属变化时，先核实是否触发替换或需要导入；未核实前维持原管理关系或保留栈外、仅引用。

## 归属与保护边界

- `RouteId`、`ResourceId`、`CreateTime` 等创建返回值只读（完整清单见创建专题），不是可写迁移开关，也不是删除保护或替换保护，不要写入 `Properties`。
- 不把 Project 的 `ResourceGroupId`、`ProtectedMode` 或工作空间接管/保护结论套成 Route 已验证能力；Route 的资源组字段是 `DwResourceGroupId`。
- 本目录未核实 Route 的导入支持、资源级保留/删除保护与替换保护，不推断缺失细节。需要评估时逐项核实：导入支持查[支持偏差检测和资源导入的资源类型](https://help.aliyun.com/zh/ros/user-guide/resource-types-that-support-drift-detection-and-resource-import)，资源级保留查[`DeletionPolicy`](https://help.aliyun.com/zh/ros/user-guide/resources)，栈级开关查[栈删除保护](https://help.aliyun.com/zh/ros/user-guide/enable-deletion-protection)；通用核实清单与更改集要求见[迁移既有 DataWorks 工作空间](knowledge://clouds/aliyun/products/dataworks/migrate-workspace.md)的“接管与删除保护”一节。这些入口不证明 Route 已支持，能力存在不等于本资源类型适用，也不替代归属不可更新约束。

## 保留既有路由

不为对齐归属删除既有路由；新建替代须经业务确认，并先迁移下游引用，旧路由保留到切换、验证与回滚完成。仅引用不改变外部路由生命周期；新建不等于业务迁移完成。归属差异、导入支持或保护能力无法核实时，停在仅引用或保留分支。
