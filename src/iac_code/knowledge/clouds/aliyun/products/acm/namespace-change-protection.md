# 命名空间配置变更与既有资源保护

返回产品入口：[应用配置管理 ACM](knowledge://clouds/aliyun/products/acm/acm.md)。创建用途、属性与输出基础、数据源查询与条件部署见入口页，本页只覆盖变更与保护决策，不重复这些内容。只在模板层面调整属性取值或引用、不涉及改名影响与资源去留时，读入口页即可；但应用改变 `Name` 取值的栈更新前，仍按本页评估。本页结论限于官方资料与模板层面的决策，不宣称云端部署或运行时结果已验证。

## 何时采用

- 把存量 ACM 命名空间迁入 ROS 资源栈统一管理（迁移接管）。
- 在已有资源栈内修改 `ALIYUN::ACM::Namespace` 的 `Name`（改名、更换参数引用等配置变更）。
- 需要删除资源栈或从栈中移除命名空间资源，但要保留云端既有实例，并评估变更对引用 `NamespaceId`、`Endpoint` 的下游应用的影响。

## 已核实事实与未知项

官方资源 schema（[ALIYUN::ACM::Namespace](https://help.aliyun.com/zh/ros/developer-reference/aliyun-acm-namespace#concept-2473472)）确认：`Name` 为必填 String、允许更新（文档未提供长度、字符集等命名约束）；`Fn::GetAtt` 返回 `NamespaceId`（命名空间 ID）与 `Endpoint`（接入点）。

以下官方未说明，不得推断或默认补齐：

- 更新 `Name` 是原地生效还是触发资源替换；更新后 `NamespaceId` 与 `Endpoint` 是否变化。「允许更新」只表示 schema 接受在更新模板中修改该属性，不等于原地更新，更不等于物理 ID 与接入点不变，三件事须分别核实。
- 新建资源与已有命名空间同名时的行为（冲突报错还是重复创建）；在模板中写入相同 `Name` 不代表纳管已有命名空间，创建型资源按 schema 语义是新建实例。
- 替换后旧命名空间中的配置项是否保留或迁移。数据源列表项的 `ConfigCount` 表明命名空间承载配置；若发生替换，新命名空间是新的隔离空间，旧配置不会自动出现在新命名空间，迁移方式离线材料未覆盖，先按 ACM 产品官方文档或控制台确认再切换，不得假设自动迁移。

## 可参照的 ROS 通用机制

以下为已对照官方页面核实的 ROS 通用能力，适用于所有资源类型，非 ACM 专有核实行为；对 ACM 资源的实际效果以云端执行为准。

- 修改更新仅修改属性、物理 ID 不变；属性不支持直接修改时，可通过替换更新删除资源后重新创建，物理 ID 发生变化，且替换更新需在更新资源栈时显式启用（[替换更新资源](https://help.aliyun.com/zh/ros/user-guide/perform-a-replacement-update-for-a-stack-resource)）。ACM `Name` 是否属于该情形未核实。
- 更改集可在更新生效前预览影响，包括是否会删除或替换资源；显式执行更改集后栈更新才真正生效，执行前可检查、修改模板（[使用更改集更新资源栈](https://help.aliyun.com/zh/ros/user-guide/create-a-change-set)）。更改集对资源栈状态有要求，涉及替换时注意「是否启用替换更新」选项，完整条件见官方文档。
- 资源级属性 `DeletionPolicy`（与 `Type`、`Properties` 平级，不写在 `Properties` 内）：`Delete` 表示删除资源栈或从栈移除资源时同时删除资源本身；`Retain` 表示上述操作时保留资源本身。官方移除指南要求未设置或为 `Delete` 时先改为 `Retain` 再移除，以防误删（[Resources 通用属性](https://help.aliyun.com/zh/ros/user-guide/resources)、[从资源栈中移除资源](https://help.aliyun.com/zh/ros/user-guide/remove-a-resource-from-a-stack)）。
- 将现有资源导入资源栈时，模板中的待导入资源必须包含 `DeletionPolicy` 属性，否则导入不成功，官方建议设为 `Retain`，并需提供资源标识符属性与取值（[将现有资源导入资源栈](https://help.aliyun.com/zh/ros/user-guide/import-an-existing-resource-to-a-stack)）。
- 栈级[删除保护](https://help.aliyun.com/zh/ros/user-guide/enable-deletion-protection)可防止整个资源栈被误删，是与资源级 `DeletionPolicy` 相互独立的通用能力，按需分别配置。

## 变更决策路径

1. 变更前核实 schema：查 `ALIYUN::ACM::Namespace` 官方资源文档或 ROS `GetResourceType`，确认 `Name` 的更新行为（原地/替换）及对 `NamespaceId`、`Endpoint` 的影响，记录结论与来源；有版本差异时以目标环境查询结果为准。查询入口与先后顺序见入口页「读取与查询顺序」，一个入口查不到再换下一个，不重复同一查询。本页离线材料未覆盖该行为。
2. 用更改集预览：为目标堆栈创建更改集，在更新生效前预览本次修改是原地修改还是删除/替换资源。预览未确认影响前不要执行；预览出现替换或删除时转第 4 条，不直接执行。这是云端操作，由调用方执行并确认。
3. 已确认原地生效且 `NamespaceId`/`Endpoint` 不变：可在栈内改名，执行前仍完成下文下游核对清单，变更后逐项复核。
4. 无法确认更新行为，或确认会触发替换：不直接在栈内改名。评估过渡方案——在栈内新增一个命名空间资源（新逻辑 ID、新 `Name`），保留旧命名空间及其配置；下游应用切换到新命名空间的 `NamespaceId` 与 `Endpoint` 并验证稳定后，再决定旧资源去留。新建得到的是新实例、新的 `NamespaceId` 与 `Endpoint`，不是原命名空间的延续。过渡期新旧并存：`DATASOURCE::ACM::Namespaces` 无名称过滤入参，列表会同时包含新旧命名空间，按列表位置或名称取值的下游逻辑必须核对（数据源细节见入口页）。
5. 旧资源在栈内且需从栈移除：先将其 `DeletionPolicy` 改为 `Retain` 再移除，避免连带删除云端实例；旧命名空间本就在栈外时不受本栈删除影响，无需额外设置。
6. 保护策略只用已核实的 ROS 通用属性与操作：`DeletionPolicy: Retain`、更改集预览、需要保护时不启用替换更新。不得臆造 ACM 专有的保护参数或行为。

## 存量命名空间纳入堆栈管理

- 纳管已有资源的通用路径是 ROS 资源导入（见上）。[官方支持导入的资源清单](https://help.aliyun.com/zh/ros/user-guide/overview-6)当前未列出 `ALIYUN::ACM::Namespace`，不得假设该类型可导入，以官方实时清单为准。
- 不支持导入时改用「新建加保留」过渡，或仅用 `DATASOURCE::ACM::Namespaces` 引用已有命名空间（只引用，不纳管，不改变生命周期归属）。不要试图在模板里声明同名资源来接管存量命名空间。

## 删除与替换保护的边界

- `DeletionPolicy: Retain` 的已核实作用范围是删除资源栈或从栈移除资源时保留资源；替换更新会删除旧资源，`Retain` 能否在替换更新中同样保留旧实例，官方文档未说明，不要假设它能阻止替换删除。需要保住旧资源时优先避免触发替换：不启用替换更新、不直接修改行为未确认的属性。
- 调用 `DeleteStack` 时，`DeletionPolicy=Retain` 的资源不论是否列入 `RetainResources` 参数都会保留；`DeletionPolicy=Delete` 的资源是否保留由 `RetainResources` 是否包含该资源决定（[Resources 通用属性](https://help.aliyun.com/zh/ros/user-guide/resources)）。过渡期的存量命名空间建议设 `Retain`，验证完成前不删除旧资源。
- 不存在已核实的 ACM 专有删除或替换保护属性；其他生态的替换保护概念（如 `UpdateReplacePolicy`）在 ROS 官方文档中未核实，不得使用。替换行为以官方 schema 与更改集预览确认，保留旧资源依靠 `Retain` 与过渡方案。

## 变更前下游核对清单

变更前枚举并记录所有引用，变更后逐项核对（运行时结果须在业务环境验证，本页不宣称已验证）：

- 盘点引用位置：应用客户端/SDK 初始化参数、连接串、配置文件、环境变量、启动参数、配置中心条目、代理或网关配置、发布流水线、定时任务、监控告警、其他资源栈的 Outputs 或跨栈引用、同栈 `Fn::GetAtt`/`Ref` 引用中引用 `Endpoint` 与 `NamespaceId` 的位置，包括硬编码取值与缓存的连接配置。
- 确认取值方式：硬编码需人工同步替换或失效；经本栈 Outputs（`Fn::GetAtt`）取值的，替换后输出值随新资源变化，确认消费这些输出的其他资源栈、流水线或脚本能感知并重新加载；经数据源列表取值的，核对按位置或名称匹配挑选的逻辑，以及依赖列表内容或数量的下游逻辑。
- 配置内容本身：确认旧命名空间中需迁移的配置项清单、由谁迁移与切换窗口内新旧配置的一致性，可用列表项 `ConfigCount` 辅助盘点存量配置数；ACM 配置级资源的 ROS 类型未核实，迁移手段以 ACM 产品官方文档或控制台为准，不得假设自动迁移。
- 回退预案：保留旧命名空间及其配置直到新链路验证通过，不在验证前删除旧资源。
- 变更后（由调用方在云端执行）：核对堆栈输出的 `NamespaceId`/`Endpoint` 与预期是否一致；若变化，同步更新全部上述引用，下游应用连通新接入点并验证配置读取后，再处置旧命名空间。

## 官方来源

- `ALIYUN::ACM::Namespace`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-acm-namespace#concept-2473472
- Resources 通用属性（`DeletionPolicy`）：https://help.aliyun.com/zh/ros/user-guide/resources
- 从资源栈中移除资源：https://help.aliyun.com/zh/ros/user-guide/remove-a-resource-from-a-stack
- 替换更新资源：https://help.aliyun.com/zh/ros/user-guide/perform-a-replacement-update-for-a-stack-resource
- 使用更改集更新资源栈：https://help.aliyun.com/zh/ros/user-guide/create-a-change-set
- 将现有资源导入资源栈：https://help.aliyun.com/zh/ros/user-guide/import-an-existing-resource-to-a-stack
- 支持导入的资源清单：https://help.aliyun.com/zh/ros/user-guide/overview-6
- 启用资源栈删除保护：https://help.aliyun.com/zh/ros/user-guide/enable-deletion-protection
