# SAE 命名空间候选归属复核：唯一命中后的地域与租户比对

本专题属于 [SAE 产品入口](knowledge://clouds/aliyun/products/sae/sae.md)，承接[存量 SAE 命名空间批量盘点](knowledge://clouds/aliyun/products/sae/sae-namespace-bulk-inventory-and-migration.md)与[匹配与基数排查](knowledge://clouds/aliyun/products/sae/sae-namespace-list-to-single-target.md)之后、把单个 `NamespaceId` 交给下游之前的最后一道判断。本页只处理 `DATASOURCE::SAE::Namespaces` 详情字段的地域与租户归属比对，不重复刷新策略、命中计数与单项查询细节。本页对应入口四步的第 3–4 步：先选查询方式、定刷新并唯一命中，再做归属比对与放行/停止。

## 何时采用

- 调用方或上游权威来源已限定目标地域（期望 `RegionId`）或目标租户（期望 `TenantId`），列表已按完整 `NamespaceId` 精确唯一命中，准备把该标识绑定到下游资源属性或栈输出。
- 唯一命中只证明标识存在且唯一，不证明该对象属于期望的地域或租户；放行前仍须逐项比对详情归属。
- 只限定一个维度时只比对该维度，另一维度可作报告信息，不作放行条件；两个维度都未限定时本页强制比对不适用，仍按唯一匹配与期望冲突规则处理，不自造期望值。
- 比对结论只对当次查询返回的快照有效：默认 `RefreshOptions: Never` 时栈更新可能沿用旧列表，跨更新沿用上次放行前先按[存量 SAE 命名空间批量盘点](knowledge://clouds/aliyun/products/sae/sae-namespace-bulk-inventory-and-migration.md)确认刷新策略或重新查询，不把上一轮的放行当成本次放行。
- 尚未收敛出唯一标识时，先回[匹配与基数排查](knowledge://clouds/aliyun/products/sae/sae-namespace-list-to-single-target.md)处理基数与停止条件；下游本身接受整份列表时不适用唯一命中规则，改按本页「下游接受列表时的逐项比对」执行。

## 依赖与字段依据

依据[官方列表数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-sae-namespaces)：

- 顶层输出只有 `NamespaceIds`（命名空间 ID 列表）与 `Namespaces`（命名空间详情列表）。归属比对只能用详情列表项内的 `RegionId`（地域ID）与 `TenantId`（租户ID）；`NamespaceIds` 不含这两个字段，只拿到 ID 列表无法完成本页比对。
- 详情项同时列出 `NamespaceId`、`NamespaceName`、`NamespaceDescription`、`AddressServerHost`。`AddressServerHost` 是主机服务地址，`NamespaceName` 是显示名称，二者都不是地域或租户归属证据。
- 官方摘录只说明 `TenantId` 为租户ID，未给出它与账号 UID、资源目录成员或伪参数的等价关系；期望值须来自调用方或权威来源，不在本页推断换算。
- 官方摘录未定义两个列表的排序或下标对应关系；定位详情项以完整 `NamespaceId` 为键，不按顺序取项。
- 标识形态 `regionId:logicalId` 或 `logicalId` 由[创建资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sae-namespace)给出；短版标识不含地域信息，标识前缀也不能替代详情返回的 `RegionId` 比对。
- 官方属性表仅列 `RefreshOptions`，未列过滤、排序或分页属性；数据源不能按地域或租户预先筛选，归属只能查回后比对。

## 比对与放行规则

1. **取期望值。** 逐维度记录权威期望（期望 `RegionId`、期望 `TenantId`）及其来源；期望本身缺失时先向调用方澄清，不用返回值反推期望。
2. **取返回值。** 在 `Namespaces` 中按完整 `NamespaceId` 定位唯一详情项，读出该项 `RegionId`、`TenantId` 的实际值。此前只引用了 `NamespaceIds` 时，先在调用方允许的字段范围内读取同一数据源的 `Namespaces` 输出补齐详情（字段已被固定时按第 7 条处理），不因未引用详情输出而跳过比对。字段不存在、为 null 或空字符串都记为「缺失/为空」，不当成「无限制」或「默认一致」。ID 列表已命中但详情列表中定位不到唯一同 `NamespaceId` 的项（无同 ID 项，或同 ID 多项）时，归属同样未获证明，按第 5 条停止并复核，不用下标、相邻项、相近名称或 `NamespaceIds` 的元素替代，也不由 ID 列表反推归属。
3. **逐项比对。** 每个已限定维度与期望逐字比对，不做大小写折叠、前缀或后缀匹配、去空格归一，也不凭 `NamespaceName`、`AddressServerHost` 或列表顺序推断归属。
4. **全部已限定维度一致才放行。** 此时才把该完整 `NamespaceId` 传给只接受单个标识的下游输入或栈输出；需要网络、应用数或发布单状态再转 `DATASOURCE::SAE::Namespace`，见[复用与查询已有 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-reuse.md)。
5. **任一维度不一致、缺失或为空，或详情项定位不到，即停止绑定。** 不输出单个目标标识，不取首项、不换一项凑一致、不按其中一方自动选择。先复核来源：期望值是否抄错、标识是否属于另一地域或租户、列表是否因默认 `Never` 未刷新而是旧快照、查询上下文（地域、账号）是否与期望一致。复核后仍不一致就保持停止并报告差异。
6. **停止后的再确认与只读边界。** 缺失或为空只说明当前无法证明归属，不证明目标不存在；需再确认详情时按[复用与查询已有 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-reuse.md)转单项查询，字段名以单项官方定义为准，不沿用列表详情字段名。本页比对不触发创建、导入、替换或删除保护；需要接管配置或更换标识回[SAE 产品入口](knowledge://clouds/aliyun/products/sae/sae.md)分流。
7. **复核是核对动作，不是扩写模板的理由。** 调用方已固定模板字段（例如只要求交付 `NamespaceIds`，或限定了属性、条件与输出）时，不为凑复核擅自补写 `Namespaces` 输出、额外属性或条件；先与调用方确认详情的取得方式（允许补充详情输出，或在模板外另行核对）。确认前拿不到详情，按第 5 条停止绑定并记为归属无法判定，不因字段被限定就跳过已限定维度的比对。停止的是归属未获证明的绑定与「已满足限定」的结论，不删除调用方要求保留的输出或参数声明。

## 下游接受列表时的逐项比对

下游直接消费 `NamespaceIds` 或 `Namespaces`（例如整份列表作为栈输出）时没有唯一命中可判，但调用方的地域或租户限定不因此失效：

- 官方属性表只有 `RefreshOptions`，没有地域或租户过滤属性，数据源不会因期望值收窄返回，`Always` 也只让栈更新时重查；把整份返回说成「已按目标地域或租户筛选」没有依据。
- 准备交付或绑定的每一项，都按完整 `NamespaceId` 在 `Namespaces` 中定位详情项，再按上节第 3 条逐维度比对；此前只引用 `NamespaceIds` 时先按第 7 条在调用方允许的字段范围内补齐 `Namespaces` 输出，ID 列表本身不含地域与租户字段。
- 全部已限定维度一致的项才算符合期望；不一致的项记为不符合，字段缺失、为空或定位不到详情项的记为无法判定，两类都不得并入「符合期望」的结论。
- 出现不符合或无法判定的项时，停止把该列表当作「满足限定条件」的结果绑定，先复核期望来源与查询上下文；确需只交付通过项时，说明这是人工核对后的子集并给出逐项依据，不声称数据源已过滤。
- 需要把列表收窄成单个标识时回[匹配与基数排查](knowledge://clouds/aliyun/products/sae/sae-namespace-list-to-single-target.md)；调用方未限定地域与租户时本节不适用，按[存量 SAE 命名空间批量盘点](knowledge://clouds/aliyun/products/sae/sae-namespace-bulk-inventory-and-migration.md)交付列表即可。

## 可检查结论要求

结论须能逐项回读，缺一项即视为未完成复核：

- **期望值**：每个已限定维度的权威期望值与来源。
- **返回值**：唯一命中详情项的完整 `NamespaceId`，并说明它按完整标识在 `Namespaces` 中定位、同标识详情项数为 1；同时给出该项 `RegionId`、`TenantId` 的实际值，或明确标注缺失/为空、详情项定位不到。
- **比对结论**：逐维度写明一致、不一致或无法比对（字段缺失/为空、详情项定位不到、同标识多项，或调用方限定字段导致详情不可得）。
- **动作**：放行绑定，或停止绑定并复核来源；停止时不交付单个标识。
- **官方字段依据**：注明取自 `Namespaces` 详情项的 `RegionId`、`TenantId`，并链接[官方列表数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-sae-namespaces)。
- **交付整份列表时**：逐项列出符合、不符合与无法判定的项及其依据，并说明交付的是数据源原始返回还是人工核对后的子集。

## 易错边界

- 把「唯一命中」当成「归属已确认」，跳过详情比对直接绑定。
- 只用 `NamespaceIds` 完成匹配就放行：ID 列表没有地域与租户字段。
- 为通过复核给调用方已固定的模板擅自补加 `Namespaces` 输出或条件，或反过来以「模板只输出 ID 列表」为由跳过已限定维度的归属比对。
- `NamespaceIds` 已唯一命中，但 `Namespaces` 中没有同 `NamespaceId` 的详情项或有多项时仍放行：归属未获证明，应停止并复核快照与查询上下文。
- 用 `NamespaceName`、`AddressServerHost` 或列表顺序推断地域、租户归属；即使名称或主机服务地址字面含地域字样，也不作归属证据。
- 把缺失或空值当成「调用方没限制」而放行，或反过来当成「目标不存在」。
- 期望只限定地域却额外要求租户一致（或反之），自造放行条件。
- 以为 `RefreshOptions: Always` 能按地域或租户筛选、保证归属；它只控制栈更新时是否重查。
- 跨类型套用字段名：单项数据源 `DATASOURCE::SAE::Namespace` 的地域输出为 `BelongRegion`，是否返回租户标识按其[官方定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-sae-namespace)核对，见[复用与查询已有 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-reuse.md)。
- 以为调用方限定地域或租户后列表会自动收窄：官方无过滤属性，未逐项比对就宣称整份列表符合限定。
- 把比对通过当成已纳管：列表数据源只读，不创建、不导入、不提供删除保护。
