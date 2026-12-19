# 存量 SAE 命名空间批量盘点与迁入分流

本专题属于 [SAE 产品入口](knowledge://clouds/aliyun/products/sae/sae.md)，与[复用与查询已有 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-reuse.md)、[存量 SAE 命名空间迁入栈管理与既有资源保护](knowledge://clouds/aliyun/products/sae/sae-namespace-import-and-protection.md)互为补充。适用范围：存量命名空间的批量盘点、单项详情补齐与迁入前分流。

## 先按管理目标分流，再按所需信息选查询

不要先读字段和刷新规则再选资源，也不要选错查询范围或重复查证。按以下顺序定位必要信息：

1. **按管理目标四选一**：
   - 盘点多个环境或多个存量命名空间、暂不接管配置 → 列表查询 `DATASOURCE::SAE::Namespaces`（本页）。
   - 已定位单个目标，需要网络、应用数或发布单状态 → 单项查询 `DATASOURCE::SAE::Namespace`，见[复用与查询已有 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-reuse.md)。
   - 目标承载既有应用、可能纳管或替换 → 先读[迁入保护专题](knowledge://clouds/aliyun/products/sae/sae-namespace-import-and-protection.md)，确认只读引用、导入纳管或新建替换后再配置资源。
   - 全新规划、栈内新建环境标识 → 直接走[创建专题](knowledge://clouds/aliyun/products/sae/sae-namespace-create.md)的 `ALIYUN::SAE::Namespace`，不经存量查询。
2. **按所需信息定查询范围**：只要标识和名称、描述、地域等基础字段，停在列表输出，不逐项查详情；需要官方列表未列出的网络或运行字段时，再从 `NamespaceIds` 选中目标转单项查询，不要停留在列表推断。
3. **定输出与核对**：`NamespaceIds` 做稳定匹配和逐目标清单，`Namespaces` 核对官方已列基础字段；未列出的字段不推断，转单项查询或按[SAE 资源字段核对与查询入口](knowledge://clouds/aliyun/products/sae/schema-lookup.md)核对。
4. **定迁入动作**：列表查询只完成盘点，不创建、不导入、不提供删除保护；迁入路径按迁入保护专题的三选一与保护机制执行。

**何时停止查阅**：本页已对照[官方列表数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-sae-namespaces)，覆盖该类型全部官方属性（仅 `RefreshOptions`）与全部顶层输出（`NamespaceIds`、`Namespaces`）。只做批量盘点且没有本页未列字段时，读完本页即可采用结论并引用该官方链接；不要再抓官方网页、调用 `GetResourceType`、按字段名跨产品搜索或为同一结论换页面。`NamespaceIds` 等字段名可能出现在其他产品，本类型结论以 ROS 类型全名和本页出处为准。输入绑定或输出引用冲突时才读[SAE 命名空间参数绑定与输出引用核对](knowledge://clouds/aliyun/products/sae/sae-namespace-binding-and-outputs.md)；出现未列字段、摘录截断、出处冲突或官方版本变化时，才按[SAE 资源字段核对与查询入口](knowledge://clouds/aliyun/products/sae/schema-lookup.md)继续。单项详情与迁入保护按管理目标转对应专题。

## 何时采用与只读边界

- 存量 SAE 命名空间较多，迁入资源栈前需要先做批量盘点，再逐项决定只读引用、导入纳管或新建替换并保护既有应用时，用 `DATASOURCE::SAE::Namespaces`。
- 需要拿到一批命名空间的标识与官方已列出的基础字段，用于后续逐项核对，而不是直接把列表当成完整配置或纳管结果。

该类型只读查询命名空间列表，不创建、不导入、也不接管生命周期；它是迁移前的盘点输入，不是迁移动作本身，也不表示列表中的对象已被资源栈管理。查询依赖目标命名空间已经存在；列表查询成功只说明拿到当前返回，不等于资源已由本资源栈管理。官方定义见[列表数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-sae-namespaces)。

## 刷新与未覆盖字段

- 官方属性表仅列 `RefreshOptions`（String、可选），该类型没有必填属性；除调用方要求传入的属性外，模板无需补齐其他属性。`Never` 是默认值，更新栈时不刷新；`Always` 才在每次更新时重查。迁移盘点要求后续更新拿到最新列表时显式传入 `Always`，否则可能继续使用上次查询结果。
- 未在官方定义中列出的过滤、排序或分页属性不要臆造；确需这些能力时先查[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-sae-namespaces)或 `GetResourceType`，不要把单项数据源的查询条件直接搬到列表数据源。

## 两类输出的分工

依据[官方数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-sae-namespaces)，列表数据源返回两类输出：

- **`NamespaceIds`：命名空间 ID 列表**。用于稳定匹配、去重和生成逐目标核对清单；它不是完整配置，也不包含名称、网络或运行状态。
- **`Namespaces`：命名空间详情列表**。每项包含官方已列出的 `NamespaceId`、`NamespaceName`、`NamespaceDescription`、`TenantId`、`AddressServerHost`、`RegionId`，用于核对标识、名称、描述、租户、主机服务地址与地域；字段含义与类型以官方定义为准。它不是「已纳管资源」标记，也不代表网络或应用运行详情。
- 按官方定义与 schema，可直接 `Fn::GetAtt` 的顶层输出名只有 `NamespaceIds` 与 `Namespaces`；`NamespaceId` 等是 `Namespaces` 列表项内的详情字段，不要当作该资源的顶层输出引用。
- 官方摘录未说明两个列表的排序或按下标一一对应的规则；需要关联时以 `NamespaceId` 为键匹配，不要按数组下标推断。

## 网络与运行详情转单项查询

批量详情列表没有列出 VPC、交换机、安全组、应用数或发布单状态。需要这些信息时，先用 `NamespaceIds` 中的稳定标识定位目标，再用 `DATASOURCE::SAE::Namespace` 逐项只读查询，并从其官方输出中读取 `VpcId`、`VpcName`、`VSwitchId`、`VSwitchName`、`SecurityGroupId`、`AppCount`、`LastChangeOrderId`、`LastChangeOrderRunning`、`LastChangeOrderStatus` 等字段。查询定位与完整输出列表见[复用与查询已有 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-reuse.md)。单项查询是核对动作，不是自动迁移；每个目标的迁入路径仍需独立决策。

## 逐项迁入分流与保护

对 `NamespaceIds` 中的每个目标，按以下顺序处理，列表本身不执行导入或保护：

1. **先稳定匹配**：用 `NamespaceId` 确认对象身份，不要用名称代替标识；再用 `Namespaces` 中的官方字段核对名称、描述、租户、地域等基础信息。未命中时按「待新建或需人工盘点」处理，不要因未列出而推断资源不存在。
2. **补齐单项事实**：涉及网络、应用数或发布单状态时，逐项声明 `DATASOURCE::SAE::Namespace` 并按其官方输出读取，不要从列表输出推断缺失字段；用作迁入或替换前判断时，按[SAE 命名空间查询刷新与迁移前运行态复核](knowledge://clouds/aliyun/products/sae/sae-namespace-query-refresh-and-runtime-check.md)确认结果新鲜度。
3. **再选迁入路径**：不需要栈接管配置选只读引用；需要接管名称、描述等可更新属性且已核实支持导入才走导入；必须更换 `NamespaceId` 或导入不可行时用 `ALIYUN::SAE::Namespace` 新建替换，并先处理存量应用与网络影响。
4. **导入前核实并保留**：导入路径先核实该资源类型的导入支持与标识符属性，导入模板设置资源级 `DeletionPolicy`，官方建议 `Retain`。列表查询本身不提供任何纳管或删除保护。

决策依据与保护机制见[存量 SAE 命名空间迁入栈管理与既有资源保护](knowledge://clouds/aliyun/products/sae/sae-namespace-import-and-protection.md)。列表查询没有批量导入语义，不能代替资源级或栈级保护；不要把 `Namespaces` 输出当作已经导入的资源清单。

## 易错边界

- 把 `NamespaceIds` 当成完整配置清单，或当成目标已被资源栈管理的证据。
- 把 `Namespaces` 当成已纳管资源清单，或据此跳过逐项导入支持核实。
- 从列表字段推断未列出的网络信息：`AddressServerHost` 是主机服务地址，不是 VPC、交换机或安全组等网络绑定结论。
- 两个列表按下标强行对应：官方未定义排序与对应关系，按 `NamespaceId` 匹配。
- 把 `DATASOURCE::SAE::Namespaces` 的列表输出与 `DATASOURCE::SAE::Namespace` 的单项输出混用。
- 忘记 `RefreshOptions` 默认 `Never`，更新栈后继续使用旧清单。
- 期望列表查询创建、导入或删除命名空间：它是只读数据源，迁入动作另行按三选一执行。
