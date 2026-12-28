# 存量 SAE 命名空间批量盘点

用 `DATASOURCE::SAE::Namespaces` 只读盘点多个命名空间。单个目标详情见[复用与查询已有 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-reuse.md)，接管配置见[存量 SAE 命名空间迁入栈管理与既有资源保护](knowledge://clouds/aliyun/products/sae/sae-namespace-import-and-protection.md)。

按需求选择列表或详情，确认是否需要刷新。单个目标须唯一匹配。已限定地域或租户时，交付前逐项核实归属。未覆盖字段见[SAE 资源字段核对与查询入口](knowledge://clouds/aliyun/products/sae/schema-lookup.md)。

- 已定位单个目标且下游只需该目标标识或详情时，跳过列表盘点，改用 `DATASOURCE::SAE::Namespace`（网络、应用数或发布单状态等详情见[复用与查询已有 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-reuse.md)），不要停留在列表页推断未列字段；列表盘点用于多目标盘点或下游接收整份列表。

## 声明位置与输出取值

- 只读查询与创建资源写在同一段：顶级 `Resources` 下的一个资源块，`Type` 为 `DATASOURCE::SAE::Namespaces`，只读语义由 `Type` 决定；ROS 模板没有单独的数据源顶级节，不必为只读查询另设段落或特殊语法。`Properties` 只放该类型的官方属性，返回值写在 `Outputs` 中，用 `Fn::GetAtt` 指向该资源块与「两类输出的分工」所列的顶层输出名。
- 段结构与这两处写法见[官方列表数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-sae-namespaces)的语法与示例，单项数据源同构（见[复用与查询已有 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-reuse.md)）；据此即可接线，不必为确认声明位置再跨产品或全库检索模板样例。

## 刷新与未覆盖字段

- 官方属性表仅列 `RefreshOptions`（String、可选、允许更新），该类型没有必填属性；除调用方要求传入的属性外，模板无需补齐其他属性。官方完整枚举只有 `Always`、`Never`：`Never` 是默认值，更新栈时不刷新；`Always` 才在每次更新时重查。它只界定资源栈更新时是否重查，不是「是否查询」的开关；改刷新策略按属性更新处理，不必为此新建数据源。迁移盘点要求后续更新拿到最新列表时显式传入 `Always`，否则可能继续使用上次查询结果。
- `RefreshOptions` 用 String 参数，按调用方命名规则绑定。必填参数不设 `Default`，`Required` 仅影响展示。仅在明确要求限制取值时设置 `AllowedValues`。详见[SAE 命名空间参数绑定与输出引用核对](knowledge://clouds/aliyun/products/sae/sae-namespace-binding-and-outputs.md)。
- 属性取值与调度开关分开：绑定 `RefreshOptions` 的参数只承载刷新策略取值（String，官方取值 `Always`/`Never`）；控制资源或输出是否启用的调度开关只用于 `Condition`，不得当作该属性的取值来源。输入参数接线出错时，逐个属性核对取值参数与条件参数各归其位，逐项清单见[SAE 命名空间参数绑定与输出引用核对](knowledge://clouds/aliyun/products/sae/sae-namespace-binding-and-outputs.md)。
- 未在官方定义中列出的过滤、排序或分页属性不要臆造；确需这些能力时先查[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-sae-namespaces)或 `GetResourceType`，不要把单项数据源的查询条件直接搬到列表数据源。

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

接管配置前按[SAE 命名空间查询刷新与迁移前运行态复核](knowledge://clouds/aliyun/products/sae/sae-namespace-query-refresh-and-runtime-check.md)检查应用和发布单。更换 ID 后仍见旧目标时查[SAE 命名空间换标识后盘点仍见旧目标的条件排查](knowledge://clouds/aliyun/products/sae/sae-namespace-old-target-after-id-change.md)。

## 核对详情字段

- 从列表字段推断未列出的网络信息：`AddressServerHost` 是主机服务地址，不是 VPC、交换机或安全组等网络绑定结论。

- 把唯一命中当成归属已确认：调用方限定地域或租户时的详情比对见[候选归属复核](knowledge://clouds/aliyun/products/sae/sae-namespace-candidate-ownership-check.md)。
