# 查询参数模板列表（DATASOURCE::POLARDB::ParameterGroups）

返回 [PolarDB 主入口](knowledge://clouds/aliyun/products/polardb/polardb.md)。本页覆盖模板 ID 未知时，在目标地域只读列出候选参数模板；选出 ID 后核对单个模板内容与重启影响见[查询参数模板详情](knowledge://clouds/aliyun/products/polardb/query-parameter-group.md)。

## 何时采用

只读数据源：查看目标地域的参数模板列表，结果供输出或下游资源引用；不创建、不修改、不删除参数模板，也不改动集群（[数据源资源页](https://help.aliyun.com/zh/ros/developer-reference/datasource-polardb-parametergroups)）。典型场景：复用既有集群、准备调参但不知道模板 ID，需要按引擎与版本筛出候选。

两步路径（先发现、再核对）：

1. **列表发现**：声明本类型，按引擎与版本筛选或不筛选列出全部，从 `ParameterGroups` 中按名称、描述、模板类型、参数数量与创建时间挑出候选，记下 `ParameterGroupId`。列表只给候选概览，参数明细仍要详情查询。
2. **详情核对**：把选出的 ID 交给 `DATASOURCE::POLARDB::ParameterGroup`，核对 `DbType`/`DbVersion` 与目标集群是否匹配、`ForceRestart` 是否要求重启，再决定后续操作，见[查询参数模板详情](knowledge://clouds/aliyun/products/polardb/query-parameter-group.md)。

- 已知模板 ID：跳过列表发现，直接用单模板详情数据源。
- 查集群而非模板用 `DATASOURCE::POLARDB::DBClusters`（[查询已有集群](knowledge://clouds/aliyun/products/polardb/query-existing-clusters.md)）；查可售规格用 `DATASOURCE::POLARDB::DBNodeClasses`（[查询可售卖节点规格](knowledge://clouds/aliyun/products/polardb/query-sellable-node-classes.md)）。对象不同，不能互相替代。
- 地域内实际有哪些模板、调用方能否查到，由部署方在云端核对；本页只覆盖模板写法与离线判断。

## 筛选属性与刷新策略

官方数据源页列出的三个属性均为 String、均**可选且允许更新**：

- `DbVersion`、`DbType`：引擎与版本筛选条件，可只写其一或都不写；`Properties` 为空 `{}` 即列出目标地域全部模板。**官方摘录中两者名称与描述互换**：中文数据源页把 `DbVersion` 描述为“数据库引擎类型，当前仅支持 MySQL”，把 `DbType` 描述为“数据库引擎版本号，取值 5.6/5.7/8.0”；而 `GetResourceType` 属性摘要写的是 `DbType` = The type of the database engine、`DbVersion` = The version of the database engine，同页返回值表也按 `DbType` 为引擎类型、`DbVersion` 为版本号描述。两处对不上，本页如实记录该现象，不凭猜测改写语义：填筛选值前以官方页当前描述与云端实际返回为准（可先不带筛选列出，再看返回项里 `DbType`/`DbVersion` 的真实取值），必要时用 `GetResourceType` 元数据复核，不要按互换后的理解硬填，也不来回对调取值“试错”。
- `5.6`/`5.7`/`8.0` 与“仅支持 MySQL”只是摘录给出的常见示例与当前范围，不是完整枚举或校验白名单；需要精确取值范围时查官方资源页与 Schema。
- 官方属性表与 `GetResourceType` 摘要都只有上述三项：没有地域、集群 ID 或模板名称类输入属性，不要臆造 `RegionId`、`DBClusterId`、`ParameterGroupName` 等筛选字段（`ParameterGroupName` 只是返回项字段）。官方描述把查询范围限定为“目标地域”的模板列表，地域取值与该地域实际模板存量由部署方在部署上下文与云端核对；要比较多个地域时分别核对，不要按一次查询跨地域返回来设计。
- `RefreshOptions`：**栈更新时**的刷新策略，不是筛选条件。`Never`（默认值）更新栈时从不刷新数据源，`Always` 每次栈更新都刷新（Schema 摘要允许值 `Always`、`Never`）。首次查询在部署时执行，默认值不代表“从不查询”。需要每次更新都取到云端最新模板存量时显式写 `Always`；希望候选列表稳定可复现、避免更新时选中的 ID 漂移时保留默认。

最小属性片段（占位符与逻辑 ID 以用户指定为准；需要每次栈更新都刷新时把 `RefreshOptions` 设为 `Always`）：

```json
"Properties": {}
```

## 输出与候选筛选

`Fn::GetAtt` 返回两个**列表**属性：`ParameterGroupIds`（模板 ID 列表）、`ParameterGroups`（模板详情列表）。列表项字段（官方数据源页）：

- `ParameterGroupId`、`ParameterGroupName`、`ParameterGroupDesc`：ID、名称与描述，用于确认挑中的是预期模板，避免误用同名或相似描述的其他模板。
- `ParameterGroupType`：`0` 系统默认模板、`1` 用户自定义模板、`2` 系统自动备份模板（应用模板后系统自动把之前的参数设置备份成模板）。复用团队自己维护的调参结果时优先看 `1`；`0` 是系统基线，`2` 是历史备份与回滚线索，不要误当作当前生效配置。
- `ForceRestart`：`0` 应用该模板不需要重启、`1` 需要重启。候选阶段即可据此排除无法安排停机窗口的模板，需重启的提前安排低峰窗口、评估连接中断影响并准备回滚预案；最终应用影响仍以详情查询与云端核对为准。
- `ParameterCounts`：模板内参数数量，用于估计改动规模。
- `DbType`、`DbVersion`：引擎类型与版本号（按返回项描述），与目标集群比对。
- `CreateTime`：创建时间，格式 `YYYY-MM-ddTHH:mm:ssZ`（UTC 时间）；同名或相似描述的模板用它区分先后，比较前注意换算本地时区。

引用与易错：

- 两个输出都是列表，`Fn::GetAtt` 指向已声明的数据源资源；消费方要的就是整份候选列表（例如直接作为 `Outputs` 的值）时整体引用即可，不必拆成单值；下游需要单个 ID 时先取 `ParameterGroupIds`，再用 `Fn::Select` 等元素选择函数按下标取元素，**先确认列表非空**，对空列表取下标会导致部署失败。没有模板满足筛选条件时结果为空列表，应放宽筛选或改在控制台核对，而不是原样重试；空列表不代表类型或写法有误。
- 列表项字段不是顶层返回属性，不要用 `Fn::GetAtt` 直接取 `ForceRestart`、`ParameterGroupType` 等；需要这类单值判断时走单模板详情数据源。列表项内部字段的引用写法官方摘录未展开，以官方数据源页与 ROS 内建函数定义为准，不臆造标量子字段；常见做法是把列表输出供人工选定 ID，再经 String 参数传给详情查询。
- 官方页把 `ParameterGroupType`、`ForceRestart` 标为 String，取值写作 `0`/`1`/`2` 与 `0`/`1`；比较时按实际返回形式处理，不要臆断数值类型，也不要把摘录取值当完整枚举。

最短片段（逻辑 ID 以用户指定为准）：

```json
{ "Fn::GetAtt": ["<数据源逻辑ID>", "ParameterGroupIds"] }
```

## 依赖与排序

- 前提：目标地域已有参数模板、调用方具备查询权限。本数据源不引用集群资源，筛选属性经参数传入也不形成隐式依赖，不会等待同栈集群创建完成。
- 需要在集群就绪后按集群引擎版本挑选模板时，用 `DependsOn` 把查询显式排在集群之后；把查询输出写进下游资源属性则形成属性引用与隐式依赖，ROS 先执行查询再创建下游资源。集群侧引擎与版本来自同栈 `DBCluster` 输入或既有集群查询，见[查询已有集群](knowledge://clouds/aliyun/products/polardb/query-existing-clusters.md)。
- 与单模板详情串联时，详情侧 `ParameterGroupId` 若引用列表输出的元素，会形成对列表查询的隐式依赖；若由调用方以 String 参数传入，两次查询相互独立，需自行保证 ID 来自同一地域。列表查询本身不校验模板与某个集群是否匹配，匹配判断在详情核对步骤完成。
- 列表查询与详情查询是两个独立数据源，两步都要在栈更新后取最新结果时，两个数据源的 `RefreshOptions` 需分别显式设 `Always`，各自独立生效。

## 易错边界

- 查询不等于应用：声明本数据源不会创建或修改模板，也不会改变集群参数。把模板应用到集群的写法现有依据未覆盖，查 PolarDB 产品文档与控制台（[产品指南](https://help.aliyun.com/zh/polardb/)），本页不推断。
- 单复数类型别混：`ParameterGroups`（本页）做地域列表发现，`ParameterGroup`（[详情专题](knowledge://clouds/aliyun/products/polardb/query-parameter-group.md)）按已知 ID 查单个模板；后者不做列表发现，前者不返回 `Parameters` 参数明细。
- 拼写：本数据源属性与输出写作 `DbType`、`DbVersion`、`ParameterGroupId`（`Db` 的 b 小写），与 `ALIYUN::POLARDB::DBCluster` 的 `DBType`/`DBVersion`（`DB` 全大写）不同；混用属于“属性不存在”类确定性错误，应修正字段名而不是原样重试。
- 栈更新后列表没变化：默认 `RefreshOptions: Never` 指栈更新时不刷新，首次查询仍在部署时执行；云端新建了模板却看不到时显式改 `Always` 再更新栈。
- 元数据/文档工具的临时性失败（DNS 解析失败、超时等）不代表该类型不存在，按[主入口](knowledge://clouds/aliyun/products/polardb/polardb.md)的降级规则处理并标注未确认项。
