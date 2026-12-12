# 查询参数模板详情（DATASOURCE::POLARDB::ParameterGroup）

返回 [PolarDB 主入口](knowledge://clouds/aliyun/products/polardb/polardb.md)。本页覆盖按已知模板 ID 只读查询单个参数模板详情，用于调整参数前的核对；集群新建或复用的选择见[集群创建与复用](knowledge://clouds/aliyun/products/polardb/cluster-create-or-reuse.md)。

## 何时采用

只读数据源：按已知的参数模板 ID 查询目标地域中**单个已存在**的参数模板详情，供其他资源或输出引用；不创建、不修改、不删除参数模板，也不改动集群（[数据源资源页](https://help.aliyun.com/zh/ros/developer-reference/datasource-polardb-parametergroup)）。典型场景：复用既有集群、计划调整参数前，先按 ID 查清模板内容，判断它与集群引擎及版本是否匹配、应用后是否需要重启，再决定后续操作。

- 已知模板 ID、需要核对模板内容与影响：声明本类型，把返回属性输出供人工核对或下游判断。
- 模板 ID 未知：本类型按 ID 查单个模板，不做列表发现；先用 `DATASOURCE::POLARDB::ParameterGroups` 在目标地域按引擎与版本只读列出候选模板、选出 ID（见[查询参数模板列表](knowledge://clouds/aliyun/products/polardb/query-parameter-groups.md)），或经控制台确认 ID 再传入，不要臆造 ID。
- 与其他只读查询同属只读发现，但对象不同，不能互相替代：按地域列出候选模板用 `DATASOURCE::POLARDB::ParameterGroups`（见[查询参数模板列表](knowledge://clouds/aliyun/products/polardb/query-parameter-groups.md)）；查账号里已有哪些集群用 `DATASOURCE::POLARDB::DBClusters`（见[查询已有集群](knowledge://clouds/aliyun/products/polardb/query-existing-clusters.md)）；查当前能买什么规格用 `DATASOURCE::POLARDB::DBNodeClasses`（见[查询可售卖节点规格](knowledge://clouds/aliyun/products/polardb/query-sellable-node-classes.md)）；本类型查的是单个参数模板，查模板不等于查集群，也不校验可售规格。
- 边界：本数据源只做查询，不创建、不修改、不删除模板，也不改动集群。创建模板见[创建参数模板与配置排查](knowledge://clouds/aliyun/products/polardb/create-parameter-group.md)；修改以及把模板应用到集群的路径仍以官方资源页与产品文档为准（[产品指南](https://help.aliyun.com/zh/polardb/)），本页不推断写法。

## 属性与刷新策略

官方数据源页列出的属性均为 String、均允许更新：

- `ParameterGroupId` **必填**：参数模板 ID，是唯一查询条件；漏写属于确定性错误，应补齐属性而不是原样重试。模板须已存在于目标地域与调用方账号，查询是否命中由部署方在云端核对。
- `RefreshOptions` 可选：**栈更新时**数据源的刷新策略，不是筛选条件。允许值 `Never`（默认值，更新栈时从不刷新数据源）、`Always`（每次栈更新都刷新）。默认值意味着首次部署后模板内容即使在云端被改过，栈更新也不会自动取到新值；需要每次更新都重新核对模板时显式写 `Always`，希望核对结果稳定可复现时保留默认。首次查询在部署时执行。

最小属性片段（占位符与逻辑 ID 以用户指定为准）：

```json
"ParameterGroupId": { "Ref": "<参数模板ID参数>" }
```

## 输出与应用前检查点

`Fn::GetAtt` 返回属性（官方数据源页）：`Parameters`（参数模板详情）、`ParameterGroupId`（模板 ID 回显）、`DbType`（数据库引擎类型）、`DbVersion`（引擎版本号）、`ForceRestart`（应用该模板是否需要重启集群）、`ParameterGroupName`/`ParameterGroupDesc`/`ParameterGroupType`（模板名称/描述/类型）、`CreateTime`（创建时间）、`ParameterCounts`（模板内参数数量）。

应用前检查点（离线判断；实际应用效果由部署方在云端核对）：

1. **引擎与版本匹配**：比对 `DbType`、`DbVersion` 与目标集群的引擎及版本，不一致的模板不要计划应用到该集群。集群侧取值来自同栈 `DBCluster` 的 `DBType`/`DBVersion` 输入，或既有集群查询的详情字段，见[集群创建与复用](knowledge://clouds/aliyun/products/polardb/cluster-create-or-reuse.md)与[查询已有集群](knowledge://clouds/aliyun/products/polardb/query-existing-clusters.md)；创建层与数据源层的版本约束是两层，不可混用。
2. **是否需重启**：`ForceRestart` 表明应用需重启集群时，提前安排业务低峰窗口、评估连接中断影响并准备回滚预案，不要当作无损变更；本数据源只给出判断依据，不执行应用。
3. **参数内容与数量**：经 `Parameters` 审阅参数明细，`ParameterCounts` 核对改动规模；用名称、描述、类型与创建时间确认查到的是预期模板，避免误用同名或相似描述的其他模板。

与列表型数据源不同，本数据源按 ID 查单个模板：`DbType`、`DbVersion`、`ForceRestart`、`ParameterCounts` 等单值属性直接 `Fn::GetAtt` 按属性名引用即可，无需 `Fn::Select` 等元素选择函数。`Parameters` 的内部字段结构、`ParameterGroupType` 的取值含义与 `ForceRestart` 的返回形式官方摘录未展开，以官方数据源页为准（两者的取值含义在列表数据源页有官方定义，见[查询参数模板列表](knowledge://clouds/aliyun/products/polardb/query-parameter-groups.md)），不要臆造标量子字段，也不要把常见取值当完整枚举。最短片段（逻辑 ID 以用户指定为准）：

```json
{ "Fn::GetAtt": ["<数据源逻辑ID>", "ForceRestart"] }
```

## 依赖与排序

- 前提：模板已存在于目标地域、调用方具备查询权限。模板 ID 经 String 参数传入不形成对同栈资源的隐式依赖；本数据源也不引用集群资源，不会等待同栈集群创建完成。
- 需要在集群就绪后再核对匹配时，用 `DependsOn` 把查询显式排在集群之后；把查询输出写进下游资源属性则形成属性引用与隐式依赖，ROS 先执行查询再创建下游资源。
- 查询是否命中、模板当前内容、应用后是否真的重启以及参数是否生效，由部署方在云端核对；本页只覆盖模板写法与离线判断。

## 易错边界

- 查询不等于应用：声明本数据源不会改变任何集群参数；把模板应用到集群的方式查官方产品文档，本页不给出未核实的写法。引擎或版本不符时先换模板或换集群，而不是强行应用。
- 栈更新后核对结论没变化：默认 `RefreshOptions: Never` 指**栈更新时**不刷新，首次查询仍在部署时执行，不要把默认值理解为“从不查询”；需要最新模板内容时显式改为 `Always` 再更新栈。
- 拼写：本数据源属性与输出写作 `ParameterGroupId`、`DbType`、`DbVersion`（`Db` 的 b 小写），与 `DATASOURCE::POLARDB::DBClusters` 一致，而与 `ALIYUN::POLARDB::DBCluster` 等资源的 `DBType`/`DBVersion`（`DB` 全大写）不同；ROS 属性名区分大小写，混用属于“属性不存在”类确定性错误，应修正字段名而不是原样重试。输入 `ParameterGroupId` 是查询条件，同名返回属性是回显，不要把它当作创建模板的入口。
- 输出属性 `Parameters`（参数详情）与模板顶层的 `Parameters`（调用方参数定义）段是两回事，不要混淆。
- 元数据/文档工具的临时性失败不代表该类型不存在，按[主入口](knowledge://clouds/aliyun/products/polardb/polardb.md)的降级规则处理并标注未确认项。
