# 迁移既有 DataWorks 网络路由

返回[大数据开发治理平台 DataWorks 产品入口](knowledge://clouds/aliyun/products/dataworks/dataworks.md)。资源定义见[`ALIYUN::DataWorks::Route`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dataworks-route)；新建字段、参数绑定与输出见[创建 DataWorks 网络路由](knowledge://clouds/aliyun/products/dataworks/create-network-route.md)，本栈路由更新失败见[排查 DataWorks 网络路由变更失败](knowledge://clouds/aliyun/products/dataworks/network-route-update-troubleshooting.md)。

本页用于把既有 DataWorks 网络路由迁入 ROS 模板、在旧模板与新模板之间移动路由声明，或评估既有路由的保留与保护。核心结论：`ALIYUN::DataWorks::Route` 的语义是创建网络资源的路由，声明它不等于接管既有路由；复用已有 `NetworkId` 只是确定新路由所属网络，不会把该网络下的旧路由变成栈内资源。三个可写属性中仅 `DestinationCidr` 允许更新，`NetworkId` 与 `DwResourceGroupId` 不允许更新，归属必须在创建前确定；`Fn::GetAtt` 返回值只读，不是迁移开关或保护能力。

入口的一次判定已可完成取舍；本页仅在需要盘点归属、区分接管与新建、或核实保护能力时读取。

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

现值应来自当前栈记录、创建返回或管理方确认的权威记录，也可在 DataWorks 控制台盘点。官方资源定义只给出创建型 Route 的返回属性，不证明存在可查询既有路由的只读 ROS 类型或 API；不要虚构查询类型名、接口名或查询返回清单，也不要把 `GetResourceType` schema 查询当作运行时路由盘点，不凭旧模板推断现值。需要接口核对时从[DataWorks 官方文档](https://help.aliyun.com/zh/dataworks/)检索当前 OpenAPI。无法确认现值或归属时，停在归属不明分支。

## 决策分支

1. **目标路由确实不存在**：包括旧模板从未部署、未上线草稿改交付模板，或已部署栈本次新增路由。按[创建专题](knowledge://clouds/aliyun/products/dataworks/create-network-route.md)核对必填属性、参数类型、引用绑定与输出；复用已有网络资源 ID 也属新建路由，不是纳管旧路由，无需迁移盘点。
2. **已存在但归属不明或外部管理**：默认保留栈外，下游仅引用已确认的路由或网络标识，不在本栈声明创建型 Route 来“接管”；即使 `NetworkId`、`DwResourceGroupId` 与现值完全一致也不纳管。不承诺导入或改绑；业务确需新配置时，经确认接受新 `RouteId`、切换与回滚成本后按新建路径处理，新建不等于旧路由迁移完成。
3. **已属本栈且配置一致**：维持现状，迁移模板时不顺手改动不可更新归属。
4. **已属本栈且仅 `DestinationCidr` 差异**：唯一可按更新处理的字段；先核对取值绑定与网络设计，再审阅变更集；更新失败转[变更失败排查](knowledge://clouds/aliyun/products/dataworks/network-route-update-troubleshooting.md)。
5. **已属本栈且 `NetworkId` 或 `DwResourceGroupId` 差异**（含创建时未填、事后补写）：两者均不允许更新，不得靠更新栈对齐归属，也不为绕过限制盲目删除重建或反复改模板硬试。优先保留既有路由或仅引用，可回退模板到实际归属；业务确需不同归属时，由网络/资源管理方确认产品侧能力，未核实前不承诺改绑可行，经确认接受新路由与迁移成本后才新建并迁移下游。
6. **换栈、改逻辑 ID 或统一纳管**：复制声明或同一 ROS 类型不会把外部路由变成本栈资源。涉及逻辑 ID 或栈归属变化时，先核实是否触发替换或需要导入；未核实前维持原管理关系或保留栈外、仅引用。

## 归属与保护边界

- 保护不可更新归属的方式是创建前确定 `NetworkId` 与 `DwResourceGroupId`，迁移时不改动它们；不是事后改模板、补写或改绑。
- `RouteId`、`ResourceId`、`CreateTime` 等创建返回值只读（完整清单见创建专题），不是可写迁移开关，也不是删除保护或替换保护，不要写入 `Properties`。
- 不把 Project 的 `ResourceGroupId`、`ProtectedMode` 或工作空间接管/保护结论套成 Route 已验证能力；Route 的资源组字段是 `DwResourceGroupId`。
- 本目录未核实 Route 的导入支持、资源级保留/删除保护与替换保护，不推断缺失细节。需要评估时逐项核实：导入支持查[支持偏差检测和资源导入的资源类型](https://help.aliyun.com/zh/ros/user-guide/resource-types-that-support-drift-detection-and-resource-import)，资源级保留查[`DeletionPolicy`](https://help.aliyun.com/zh/ros/user-guide/resources)，栈级开关查[栈删除保护](https://help.aliyun.com/zh/ros/user-guide/enable-deletion-protection)；通用核实清单与更改集要求见[迁移既有 DataWorks 工作空间](knowledge://clouds/aliyun/products/dataworks/migrate-workspace.md)的“接管与删除保护”一节。这些入口不证明 Route 已支持，能力存在不等于本资源类型适用，也不替代归属不可更新约束。

## 保留既有路由

不为对齐归属删除既有路由；新建替代须经业务确认，并先迁移下游引用，旧路由保留到切换、验证与回滚完成。仅引用不改变外部路由生命周期；新建不等于业务迁移完成。归属差异、导入支持或保护能力无法核实时，停在仅引用或保留分支。

## 常见误判

- 把“复用已有 `NetworkId`”误当“接管该网络下既有路由”，或把创建型 Route 声明当作接管声明。
- 把未部署草稿中的声明当作既有资源而拒绝新建。
- 为对齐 `NetworkId` 或 `DwResourceGroupId` 反复改模板、更新栈，失败后删除重建；把归属差异误判为语法/权限问题，或把 `DwResourceGroupId` 当可更新字段事后补写。
- 混用 `RouteId`、`ResourceId`、`NetworkId`，或把 Project 的输入字段与输出名套到 Route。
- 虚构只读查询资源、路由查询接口或未经核实的返回属性来“先查后纳管”；把只读返回值当作运行时查询能力或删除保护，或承诺未核实的导入与改绑能力。
