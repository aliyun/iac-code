# SAE 命名空间换标识后盘点仍见旧目标的条件排查

本专题属于 [SAE 产品入口](knowledge://clouds/aliyun/products/sae/sae.md)，承接入口「已由栈管理、必须更换 `NamespaceId`」之后的复核：换过（或认为换过）标识后，`DATASOURCE::SAE::Namespaces` 批量盘点或 `DATASOURCE::SAE::Namespace` 单项查询仍返回旧目标。先按[SAE 命名空间查询刷新与迁移前运行态复核](knowledge://clouds/aliyun/products/sae/sae-namespace-query-refresh-and-runtime-check.md)排除旧快照，再按本页分流；名称、描述与标识短段的约束归属见[SAE 命名空间名称、描述与标识短段约束分流](knowledge://clouds/aliyun/products/sae/sae-namespace-name-id-constraints-and-change.md)，新建替换与既有资源保护见[存量 SAE 命名空间迁入栈管理与既有资源保护](knowledge://clouds/aliyun/products/sae/sae-namespace-import-and-protection.md)。

## 何时采用

- 已按「必须更换 `NamespaceId`」分支执行新建替换，或需要确认替换结果，随后批量盘点、单项查询仍出现旧目标。
- 仅调整过 `NamespaceName`、`NamespaceDescription`，发现目标「没有换」或「旧目标还在」，不确定是否发生了标识变更。
- 需要判断旧目标存在的原因，并决定重查、回到变更分流、确认保留结果还是修正下游引用；不把旧目标存在直接当作替换失败。
- 只想确认名称或描述更新、或只想做普通查询刷新时，先走[约束分流](knowledge://clouds/aliyun/products/sae/sae-namespace-name-id-constraints-and-change.md)或[查询刷新](knowledge://clouds/aliyun/products/sae/sae-namespace-query-refresh-and-runtime-check.md)，本页不重复。

尚未执行变更、只做日常盘点或把列表收敛成单目标时，先读[存量 SAE 命名空间批量盘点](knowledge://clouds/aliyun/products/sae/sae-namespace-bulk-inventory-and-migration.md)与[SAE 命名空间列表转单目标引用：匹配与基数排查](knowledge://clouds/aliyun/products/sae/sae-namespace-list-to-single-target.md)；发布单状态判读见[SAE 命名空间常见故障与配置排查](knowledge://clouds/aliyun/products/sae/sae-namespace-troubleshooting.md)。

## 官方依据与边界

依据 [ALIYUN::SAE::Namespace 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sae-namespace)，`NamespaceId` 必填且不允许更新，`NamespaceName`、`NamespaceDescription` 允许更新，`Fn::GetAtt` 仅返回 `NamespaceId`；模板换 ID 不是原地改标识，而是指向新建/替换。两类数据源只读、不接管生命周期，`RefreshOptions` 默认 `Never`，更新资源栈不重查（[单项数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-sae-namespace)、[列表数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-sae-namespaces)）。

## 排查顺序：先旧快照，再标识，再保留，最后下游

### 第一步：先排除旧快照

**判别条件**：两类数据源都只返回查询时点事实；`RefreshOptions` 默认 `Never`，更新资源栈不重查。旧目标可能只是上次查询的快照，既不说明当前仍存在，也不说明替换失败。

**核对对象**：本次结论是否来自一次新的查询；栈内数据源是否因默认 `Never` 沿用旧输出；需要当前结果时按[SAE 命名空间查询刷新与迁移前运行态复核](knowledge://clouds/aliyun/products/sae/sae-namespace-query-refresh-and-runtime-check.md)重新查询，或设置 `RefreshOptions: Always` 后更新栈。

**结论与停止点**：重查后旧目标消失，判为旧快照，记录重查时点与结果即停止；未重查前不进入后续判断，也不据旧列表断定替换失败。

### 第二步：核实本次是否真的换了标识

**判别条件**：`NamespaceId` 必填且不允许更新，`NamespaceName`、`NamespaceDescription` 允许更新。只改名称或描述不改变标识；标识短段或地域前缀变化才形成新的 `NamespaceId`。

**核对对象**：变更前后模板里 `NamespaceId` 属性的完整取值、栈内实际资源的标识、本次查询输出中的 `NamespaceId`、`NameSpaceShortId`、`BelongRegion`；逐字比对完整标识，不用 `NamespaceName`、模板逻辑 ID 或参数名代替。

**结论与停止点**：标识未变时，「旧目标」就是同一个命名空间——回到[SAE 命名空间名称、描述与标识短段约束分流](knowledge://clouds/aliyun/products/sae/sae-namespace-name-id-constraints-and-change.md)按可更新属性走栈更新，不新建、不导入、不替换；确认名称或描述更新生效后停止。

### 第三步：已换标识时先判保留，不直接判失败

**判别条件**：更换 `NamespaceId` 是新建替换，不是对存量命名空间原地改 ID。旧资源带 `DeletionPolicy: Retain` 并被替换或移出模板时，命名空间本身按保留策略留存（[资源（Resources）](https://help.aliyun.com/zh/ros/user-guide/resources)、[从资源栈中移除资源](https://help.aliyun.com/zh/ros/user-guide/remove-a-resource-from-a-stack)）；旧目标仍在盘点中可能是保留生效的结果。替换是否完成，看新 `NamespaceId` 是否已创建并可查询到，而不是看旧目标是否消失。

**核对对象**：旧资源的 `DeletionPolicy` 是否为 `Retain` 且写在资源块顶层；资源栈更新结果中旧资源与新资源各自的状态；新 `NamespaceId` 对应的命名空间是否已存在。

**结论与停止点**：新目标已存在且旧目标受保留，不判替换失败，继续第四步。旧资源未设 `Retain` 却仍存在，或新目标未创建，属未确认：按[存量 SAE 命名空间迁入栈管理与既有资源保护](knowledge://clouds/aliyun/products/sae/sae-namespace-import-and-protection.md)继续核对栈更新与替换路径，不臆断成因。

### 第四步：核对下游实际取值

**判别条件**：旧目标存在不等于业务仍在使用旧标识；以命名空间标识为输入的下游资源与栈输出的实际取值，决定配置与引用落在哪个命名空间。

**核对对象**：逐个下游资源与栈输出的 `NamespaceId` 来源——参数默认值、`Ref`、`Fn::GetAtt` 或固定值——以及解析后的实际值指向新标识还是旧标识。`ALIYUN::SAE::ConfigMap`、`ALIYUN::SAE::Secret` 等下游先确认其 `NamespaceId` 仍指向旧值还是已切到新值，不要只看资源是否创建成功；条件未生效或引用链断裂时先修复接线，这不是旧命名空间删除失败。应用部署、网络绑定或负载均衡仍指向旧命名空间时，按[迁入与保护](knowledge://clouds/aliyun/products/sae/sae-namespace-import-and-protection.md)核对影响。接线逐项核对见[SAE 命名空间参数绑定与输出引用核对](knowledge://clouds/aliyun/products/sae/sae-namespace-binding-and-outputs.md)。

**结论与停止点**：下游已指向新标识，判为保留结果：确认旧目标按预期保留即可停止；确需删除旧目标，先用 `DATASOURCE::SAE::Namespace` 在贴近动作时点核对 `AppCount` 与 `VpcId`、`VSwitchId` 等网络绑定（[单项数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-sae-namespace)），未核实应用与网络影响前不删除。下游仍指向旧标识，判为下游旧引用：修正下游引用并复核实际取值指向新标识后停止；若属有意的双运行，记录决策并停止。

## 结论分流总表

| 判别结果 | 下一步 | 停止点 |
|---|---|---|
| 重查后旧目标消失 | 无需处理 | 记录重查时点与结果 |
| 仅名称/描述变化，标识未变 | 回[约束分流](knowledge://clouds/aliyun/products/sae/sae-namespace-name-id-constraints-and-change.md)走可更新属性更新 | 名称或描述确认生效 |
| 新标识未落地 | 回[创建 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-create.md)或[迁入与保护](knowledge://clouds/aliyun/products/sae/sae-namespace-import-and-protection.md)处理创建/替换或失败 | 新目标创建结果或失败原因确认前不删除旧目标 |
| 已换标识，旧目标受保留，下游已指向新标识 | 确认保留结果；需要清理先核对 `AppCount` 与网络绑定 | 未核实应用与网络影响前不删除；处理决定与依据记录后停止 |
| 下游仍指向旧标识 | 修正下游引用后复核 | 下游实际取值指向新标识 |
| 旧/新完整 `NamespaceId`、栈事件或下游实际取值缺任一项 | 标注未确认 | 按[SAE 资源字段核对与查询入口](knowledge://clouds/aliyun/products/sae/schema-lookup.md)或官方查询入口继续，不推断、不删除 |

## 复核结论要求

结论必须能回读出三项：**判别条件**（是否已重查、标识是否真的变化、旧资源是否受保留、下游指向哪里）、**核对对象**（比对过的完整 `NamespaceId`、数据源输出、下游实际取值）、**停止点**（落在结论分流总表哪一行）。缺任一项时继续对应步骤；不得把「旧目标仍在盘点中」单独当作替换失败结论。

## 易错边界

- 不重查就判替换失败：默认 `Never` 下旧列表可能只是上次查询的快照。
- 把仅改名称或描述当作换标识，触发不必要的新建替换；或把真换标识当作名称变更，跳过下游核对。
- 用 `NamespaceName`、模板逻辑 ID 或参数名代替完整 `NamespaceId` 做核对。
- 把 `Retain` 保留的旧目标当作失败残留立即删除：删除前未核对 `AppCount` 与网络绑定。
- 新旧目标并存即判「重复创建」或「替换失败」：换标识后并存可能是保留结果。
- 只看模板不看实际取值：下游引用未解析核对就断定已切换，或只改下游模板引用不核对云端实际取值与条件是否生效。
- 旧资源未受保留却仍存在、或新目标未创建时臆断成因：按未确认处理并回到迁入与保护排查。

本页不粘贴完整模板或属性表；字段级定义以[ALIYUN::SAE::Namespace 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sae-namespace)为准，导入、替换与保护细节以[迁入与保护](knowledge://clouds/aliyun/products/sae/sae-namespace-import-and-protection.md)为准。
