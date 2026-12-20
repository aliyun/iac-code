# 存量 SAE 命名空间批量盘点

本专题属于 [SAE 产品入口](knowledge://clouds/aliyun/products/sae/sae.md)，承接入口“不接管配置且需要盘点多个目标”的分支；单个目标详情见[复用与查询已有 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-reuse.md)，需要接管配置见[存量 SAE 命名空间迁入栈管理与既有资源保护](knowledge://clouds/aliyun/products/sae/sae-namespace-import-and-protection.md)。本页只处理 `DATASOURCE::SAE::Namespaces` 的字段、输出与转查边界，不重复迁入分流。

## 决策顺序与可停点

入口四步在本页的落点：①选查询方式（多目标盘点、下游接收整份列表，或下游要单个标识但目标未定位——后者查回列表按③收敛）→②定刷新（见「刷新与未覆盖字段」）→③匹配与归属（见「两类输出的分工」）→④放行或停止（见「两类输出的分工」末条）。调用方未限定地域与租户时第③步的强制比对不适用，[候选归属复核](knowledge://clouds/aliyun/products/sae/sae-namespace-candidate-ownership-check.md)与[匹配与基数排查](knowledge://clouds/aliyun/products/sae/sae-namespace-list-to-single-target.md)都不必预读；下游接收整份列表、输出只取本页所列顶层输出名、输入参数已由调用方点名绑定时，本页已足够接线（接线事实见「刷新与未覆盖字段」），不必再读[参数绑定与输出核对](knowledge://clouds/aliyun/products/sae/sae-namespace-binding-and-outputs.md)，也不必为类型名、属性名或枚举在 `knowledge://` 全库检索。只有收敛单目标、逐项归属比对、转单项详情、迁入或报错才按对应专题继续。

## 何时采用与只读边界

- 存量 SAE 命名空间较多，模板只读盘点多个环境或多个命名空间，需要拿到标识与官方已列基础字段时，用 `DATASOURCE::SAE::Namespaces`。
- 需要后续逐项核对、匹配或转单项查询，而不是直接把列表当成完整配置、纳管结果或删除保护。
- 已定位单个目标且下游只需该目标标识或详情时，跳过列表盘点，改用 `DATASOURCE::SAE::Namespace`（网络、应用数或发布单状态等详情见[复用与查询已有 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-reuse.md)），不要停留在列表页推断未列字段；列表盘点用于多目标盘点或下游接收整份列表。

该类型只读查询命名空间列表，不创建、不导入、也不接管生命周期；它是迁移前的盘点输入，不是迁移动作本身，也不表示列表中的对象已被资源栈管理。查询依赖目标命名空间已经存在；列表查询成功只说明拿到当前返回，不等于资源已由本资源栈管理。官方定义见[列表数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-sae-namespaces)。

## 声明位置与输出取值

- 只读查询与创建资源写在同一段：顶级 `Resources` 下的一个资源块，`Type` 为 `DATASOURCE::SAE::Namespaces`，只读语义由 `Type` 决定；ROS 模板没有单独的数据源顶级节，不必为只读查询另设段落或特殊语法。`Properties` 只放该类型的官方属性，返回值写在 `Outputs` 中，用 `Fn::GetAtt` 指向该资源块与「两类输出的分工」所列的顶层输出名。
- 段结构与这两处写法见[官方列表数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-sae-namespaces)的语法与示例，单项数据源同构（见[复用与查询已有 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-reuse.md)）；据此即可接线，不必为确认声明位置再跨产品或全库检索模板样例。

## 刷新与未覆盖字段

- 官方属性表仅列 `RefreshOptions`（String、可选、允许更新），该类型没有必填属性；除调用方要求传入的属性外，模板无需补齐其他属性。官方完整枚举只有 `Always`、`Never`：`Never` 是默认值，更新栈时不刷新；`Always` 才在每次更新时重查。它只界定资源栈更新时是否重查，不是「是否查询」的开关；改刷新策略按属性更新处理，不必为此新建数据源。迁移盘点要求后续更新拿到最新列表时显式传入 `Always`，否则可能继续使用上次查询结果。
- 官方枚举只是资源属性取值边界，不是参数校验要求：调用方未点名该输入的取值限制时保持最小参数声明，不把资源枚举自动转成 `AllowedValues`；已点名时按其要求写入，完整枚举直接用本页已核实的 `Always`、`Never`，不必再查 schema 或联网确认完整性。未点名具体取值的条件式通用措辞不构成出处冲突，不必为它联网核对或换页确认。校验落点的通用判断见[SAE 命名空间参数绑定与输出引用核对](knowledge://clouds/aliyun/products/sae/sae-namespace-binding-and-outputs.md)的「约束字段是否显式写入」。该类型只有 `RefreshOptions` 一个输入，本页已覆盖其取值、刷新判断与参数接线：参数名按调用方约定（显式指定的照用，未指定的按调用方默认命名规则原文执行，不检索确认出处、示例或分隔符），类型随资源定义（本输入为 String），必填靠不设置 `Default`、未点名不加 `Required`（仅前端展示、不参与校验），输出用顶层输出名 `Fn::GetAtt`、不以输入参数或资源本身替代。据此即可交付；绑定/输出报错、命名约定未定或要求超出本页覆盖时才读该专题。
- 属性取值与调度开关分开：绑定 `RefreshOptions` 的参数只承载刷新策略取值（String，官方取值 `Always`/`Never`）；控制资源或输出是否启用的调度开关只用于 `Condition`，不得当作该属性的取值来源。输入参数接线出错时，逐个属性核对取值参数与条件参数各归其位，逐项清单见[SAE 命名空间参数绑定与输出引用核对](knowledge://clouds/aliyun/products/sae/sae-namespace-binding-and-outputs.md)。
- 未在官方定义中列出的过滤、排序或分页属性不要臆造；确需这些能力时先查[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-sae-namespaces)或 `GetResourceType`，不要把单项数据源的查询条件直接搬到列表数据源。
- 本页已对照官方定义，覆盖该类型全部官方属性与全部顶层输出，「无必填属性」与两个顶层输出名都已核实；下游接受整份列表、调用方又未限定地域或租户时，本页即足够，不预读单项复用、匹配与基数、候选归属复核专题。只做批量盘点且没有本页未列字段时，读完即可采用结论并引用官方链接；不要再抓网页、调用 `GetResourceType`、跨产品搜索或为同一结论换页面。字段未覆盖、摘录截断、出处冲突或官方版本变化时，才按[SAE 资源字段核对与查询入口](knowledge://clouds/aliyun/products/sae/schema-lookup.md)继续；输入绑定或输出引用冲突读[SAE 命名空间参数绑定与输出引用核对](knowledge://clouds/aliyun/products/sae/sae-namespace-binding-and-outputs.md)。

## 两类输出的分工

依据[官方数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-sae-namespaces)，列表数据源返回两类输出：

- **`NamespaceIds`：命名空间 ID 列表**。用于稳定匹配、去重和生成逐目标核对清单；它不是完整配置，也不包含名称、网络或运行状态。
- **`Namespaces`：命名空间详情列表**。每项包含官方已列出的 `NamespaceId`、`NamespaceName`、`NamespaceDescription`、`TenantId`、`AddressServerHost`、`RegionId`，用于核对标识、名称、描述、租户、主机服务地址与地域；字段含义与类型以官方定义为准。它不是「已纳管资源」标记，也不代表网络或应用运行详情。
- 按官方定义与 schema，可直接 `Fn::GetAtt` 的顶层输出名只有 `NamespaceIds` 与 `Namespaces`；`NamespaceId` 等是 `Namespaces` 列表项内的详情字段，不要当作该资源的顶层输出引用。
- 调用方以中文语义点名所需输出时，按本节官方描述直接映射到顶层属性名（ID 列表→`NamespaceIds`，详情列表→`Namespaces`），不必为核对描述措辞联网抓取官方页或预读其他专题。
- 官方摘录未说明两个列表的排序或按下标一一对应的规则；需要关联时以 `NamespaceId` 为键匹配，不要按数组下标推断。
- 批量结果要转成下游单个 `NamespaceId` 时，先按[匹配与基数排查](knowledge://clouds/aliyun/products/sae/sae-namespace-list-to-single-target.md)确认唯一命中；调用方已限定地域或租户时，唯一命中后仍须按[候选归属复核](knowledge://clouds/aliyun/products/sae/sae-namespace-candidate-ownership-check.md)逐项比对详情 `RegionId`、`TenantId` 与权威期望，不一致、缺失或为空即停止绑定。命中 0 次、多于 1 次或只有显示名称时停止，不取首项、整表或详情对象。下游直接接受整份列表时没有唯一命中可判，但地域或租户限定不失效：官方无过滤属性，数据源不会因期望值收窄返回，仍按同一专题对准备交付的每一项比对后再交付。

## 网络与运行详情转单项查询

批量详情列表没有列出 VPC、交换机、安全组、应用数或发布单状态。需要这些信息时，先用 `NamespaceIds` 中的稳定标识定位目标，再用 `DATASOURCE::SAE::Namespace` 逐项只读查询，并从其官方输出中读取 `VpcId`、`VpcName`、`VSwitchId`、`VSwitchName`、`SecurityGroupId`、`AppCount`、`LastChangeOrderId`、`LastChangeOrderRunning`、`LastChangeOrderStatus` 等字段。查询定位与完整输出列表见[复用与查询已有 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-reuse.md)。

## 从清单到迁入动作

对 `NamespaceIds` 中的每个目标，先用 `NamespaceId` 确认对象身份，不要用名称代替标识；再用 `Namespaces` 中的官方字段核对名称、描述、租户、地域等基础信息。未命中时按「待新建或需人工盘点」处理，不要因未列出而推断资源不存在。

清单本身不执行导入或保护；需要接管配置的目标先回到[SAE 产品入口](knowledge://clouds/aliyun/products/sae/sae.md)完成单点分流，导入、替换与 `DeletionPolicy: Retain` 要求见[存量 SAE 命名空间迁入栈管理与既有资源保护](knowledge://clouds/aliyun/products/sae/sae-namespace-import-and-protection.md)。把输出用作迁入或替换前判断时，按[SAE 命名空间查询刷新与迁移前运行态复核](knowledge://clouds/aliyun/products/sae/sae-namespace-query-refresh-and-runtime-check.md)确认结果新鲜度。更换 `NamespaceId` 后清单仍见旧目标时，先按[SAE 命名空间换标识后盘点仍见旧目标的条件排查](knowledge://clouds/aliyun/products/sae/sae-namespace-old-target-after-id-change.md)区分旧快照、未真正换标识、保留结果与下游旧引用。

## 易错边界

- 把 `NamespaceIds` 当成完整配置清单，或当成目标已被资源栈管理的证据。
- 把 `Namespaces` 当成已纳管资源清单，或据此跳过逐项导入支持核实。
- 从列表字段推断未列出的网络信息：`AddressServerHost` 是主机服务地址，不是 VPC、交换机或安全组等网络绑定结论。
- 两个列表按下标强行对应：官方未定义排序与对应关系，按 `NamespaceId` 匹配。
- 把 `DATASOURCE::SAE::Namespaces` 的列表输出与 `DATASOURCE::SAE::Namespace` 的单项输出混用。
- 忘记 `RefreshOptions` 默认 `Never`，更新栈后继续使用旧清单。
- 把唯一命中当成归属已确认：调用方限定地域或租户时的详情比对见[候选归属复核](knowledge://clouds/aliyun/products/sae/sae-namespace-candidate-ownership-check.md)。
- 期望列表查询创建、导入或删除命名空间：它是只读数据源，迁入动作另行处理。
