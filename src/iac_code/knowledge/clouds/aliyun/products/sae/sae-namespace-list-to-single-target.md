# SAE 命名空间列表转单目标引用：匹配与基数排查

本专题属于 [SAE 产品入口](knowledge://clouds/aliyun/products/sae/sae.md)，承接[存量 SAE 命名空间批量盘点](knowledge://clouds/aliyun/products/sae/sae-namespace-bulk-inventory-and-migration.md)之后的引用判断：`DATASOURCE::SAE::Namespaces` 已返回列表，而下游配置或栈输出只接受一个命名空间标识。收敛出唯一标识后的单项详情见[复用与查询已有 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-reuse.md)，参数与输出拼写核对见[SAE 命名空间参数绑定与输出引用核对](knowledge://clouds/aliyun/products/sae/sae-namespace-binding-and-outputs.md)。本页只处理匹配、基数与只读边界，不重复创建、迁入或单项查询细节。本页对应入口四步的第 3 步（收敛单目标），通过后接第 4 步放行或停止。

## 何时采用

- 批量盘点已返回列表，下游资源属性或栈输出明确只接受一个 `NamespaceId`，写入或执行前需要判断这份列表能否收敛成一个目标。
- 调用方或上游权威来源提供了完整 `NamespaceId`，需要在列表结果中确认存在且唯一。
- 调用方或权威来源在完整标识之外还限定了目标地域或租户：唯一命中后须先通过[候选归属复核](knowledge://clouds/aliyun/products/sae/sae-namespace-candidate-ownership-check.md)，通过才允许绑定。
- 出现零命中、多命中、只有显示名称或短版 ID 时，本页给出停止复核条件；它不是自动取首项或按名称猜目标的规则。
- 下游本身接受列表，或目标标识已单独确定且无需盘点时，不适用本页，直接按[SAE 产品入口](knowledge://clouds/aliyun/products/sae/sae.md)分流；调用方仍限定地域或租户时，按[候选归属复核](knowledge://clouds/aliyun/products/sae/sae-namespace-candidate-ownership-check.md)对列表逐项比对。

`DATASOURCE::SAE::Namespaces` 是只读列表数据源，不创建、不导入、不纳管、不提供删除保护；官方属性表仅列 `RefreshOptions`，未列过滤、排序或分页属性（[官方列表数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-sae-namespaces)）。`RefreshOptions` 只控制栈更新时是否刷新，`Never` 为默认值，`Always` 才在更新时重查；它不是选择器、过滤器或基数校验。

## 先区分标识列表与详情列表

依据[官方列表数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-sae-namespaces)，该资源顶层输出只有两类：

- `NamespaceIds` 是命名空间 ID 列表。它是候选标识集合，不是单个标识，也不包含名称、网络或运行状态。
- `Namespaces` 是命名空间详情列表。每个元素是详情对象，包含 `NamespaceId`、`NamespaceName`、`NamespaceDescription`、`TenantId`、`AddressServerHost`、`RegionId` 等官方已列字段；整份列表和单个详情对象都不是标识。
- `NamespaceId` 是 `Namespaces` 列表项内的字段，不是 `DATASOURCE::SAE::Namespaces` 的顶层 `Fn::GetAtt` 输出名。
- 官方未定义两个列表的排序或下标对应关系。需要关联或选取时以 `NamespaceId` 为键核对，不用首项、固定下标或“看起来是目标”的一项替代唯一匹配。

## 唯一匹配与停止条件

1. **先取得已知完整标识。** 匹配键必须是调用方或上游权威来源给出的 `NamespaceId` 值，并与返回值逐字比对；`NamespaceName`、模板逻辑 ID、参数名都不是匹配键。官方创建资源定义列出 `NamespaceId` 可为 `regionId:logicalId` 或 `logicalId`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sae-namespace)）；仅有 `NameSpaceShortId` 或 `NamespaceName` 时，先取得完整标识或改按单项数据源官方查询属性核实，不能放宽列表匹配。
2. **统计精确命中数。** 在 `NamespaceIds` 的元素或 `Namespaces[].NamespaceId` 中统计与已知完整标识完全相同的条目；不做大小写折叠、前缀匹配或名称推断。
3. **零命中：停止复核。** 核对标识拼写、是否把短版 ID 当成完整 ID、地域与账号上下文，以及列表是否因默认 `Never` 未刷新。零命中不能证明资源不存在，也不能为凑目标新建命名空间后当作“已唯一匹配”。
4. **唯一命中：先复核归属，再引用。** 命中数为 1 只证明标识存在。调用方已限定地域或租户时，先通过[候选归属复核](knowledge://clouds/aliyun/products/sae/sae-namespace-candidate-ownership-check.md)的详情 `RegionId`、`TenantId` 逐项比对才放行绑定；未限定时确认无第 6 条期望冲突后即可引用。若还需网络、应用数或发布单状态，转 `DATASOURCE::SAE::Namespace` 查询，不从列表详情推断未列字段。
5. **多命中：停止复核。** 不取首项、不按返回顺序或创建时间挑选，也不用 `NamespaceName` 自动消歧；先由调用方或权威来源澄清。详情字段可用于人工核对，不能替代标识计数。
6. **标识与期望信息冲突：停止复核。** 唯一命中项的 `NamespaceName`、`RegionId`、`TenantId` 等与调用方期望不一致，或已限定维度的详情字段缺失、为空时，先确认地域、租户、环境或标识是否抄错，不按其中一方自动选择；逐项比对与放行/停止动作见[候选归属复核](knowledge://clouds/aliyun/products/sae/sae-namespace-candidate-ownership-check.md)。

不得把 `NamespaceIds` 整个列表、`Namespaces` 整个列表、详情对象、首项或任何非标识字段当成单个命名空间标识。若下游要求的是短版 `NameSpaceShortId` 而不是 `NamespaceId`，不要从本页推断转换规则；先按对应资源官方定义核对标识形态。

## 只读与结果新鲜度边界

- 列表查询只返回查询时点事实；命中后的 `NamespaceId` 只表示当时查到目标，不表示目标已由本资源栈创建、导入或保护。
- 官方属性表未列过滤、排序或分页属性，不能依赖数据源参数预先筛出唯一目标；唯一性由完整标识精确匹配与命中计数承担。
- `RefreshOptions` 默认 `Never`，栈更新后可能继续使用旧列表。用列表结果做动作前，按[批量盘点](knowledge://clouds/aliyun/products/sae/sae-namespace-bulk-inventory-and-migration.md)确认是否需要 `Always` 或重新查询。
- 批量详情未包含 VPC、应用数或发布单状态；收敛出唯一标识后需要这些信息，再转单项查询。
- 导入、替换与删除保护不在列表数据源能力内，回到[SAE 产品入口](knowledge://clouds/aliyun/products/sae/sae.md)分流。

## 常见故障分支

- **下游类型不匹配**：下游要求单个标识却收到 List 时，先查是否直接绑定了 `NamespaceIds` 或 `Namespaces`。修复方向是先完成唯一匹配，再把完整 `NamespaceId` 作为单值输入；不是把首项或固定下标包装成“已选择”。
- **引用层级错误**：对列表数据源直接 `Fn::GetAtt` 顶层 `NamespaceId` 属于输出名错误；`NamespaceId` 是详情列表项字段。输出引用与属性拼写逐项核对见[SAE 命名空间参数绑定与输出引用核对](knowledge://clouds/aliyun/products/sae/sae-namespace-binding-and-outputs.md)。
- **以为刷新即筛选**：`RefreshOptions: Always` 只让栈更新时重查列表，不缩小范围、不排序、不保证唯一命中。
- **把名称当选择器**：`NamespaceName` 可用于报告候选和人工核对期望，但不是稳定唯一键；只有完整 `NamespaceId` 的唯一精确命中才可作为选择依据。
- **把唯一命中当归属证明**：调用方限定地域或租户时，跳过详情 `RegionId`、`TenantId` 比对直接绑定会误绑定，见[候选归属复核](knowledge://clouds/aliyun/products/sae/sae-namespace-candidate-ownership-check.md)。
- **把未命中当成不存在**：列表是查询时点快照，默认 `Never` 下更新栈后可能仍是旧结果。需新鲜结果时按刷新规则处理，仍零命中才把“未确认存在”作为排查结论。
- **把列表查询当纳管**：唯一命中只说明查询到目标，不说明目标已由本栈创建、导入或保护。

## 复核结论要求

处理该类引用时，结论必须能回读出以下各项：

- **停止条件**：零命中、多命中、缺少完整 `NamespaceId`、仅有 `NamespaceName` 或 `NameSpaceShortId`，或唯一命中但归属复核不一致、缺失、为空时，不输出单个目标、不绑定。
- **唯一匹配依据**：说明使用的完整 `NamespaceId`，以及它在 `NamespaceIds` 或 `Namespaces[].NamespaceId` 中的精确命中数为 1。
- **归属复核证据（调用方已限定地域或租户时）**：按[候选归属复核](knowledge://clouds/aliyun/products/sae/sae-namespace-candidate-ownership-check.md)给出期望值、返回值、逐维度比对结论、放行或停止动作及官方字段依据。
- **列表只读边界**：列表数据源不创建、不导入、不提供删除保护，官方属性表未列过滤、排序或分页属性；`RefreshOptions` 只影响刷新。

停止时报告目标标识、观察到的命中数和已核对项即可；不得把整份 `NamespaceIds`、`Namespaces` 列表、详情对象或首项当作单个标识交付。
