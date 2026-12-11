# 查询已有集群列表（DATASOURCE::POLARDB::DBClusters）

何时采用：需要按引擎、版本、资源组等条件动态发现环境中已有 PolarDB 集群，并把结果供其他资源或输出引用时阅读本页。已知单个集群 ID 时直接以 String 参数传入，无需声明数据源；同栈新建集群直接引用其返回属性。


## DATASOURCE::POLARDB::DBClusters（查询已有集群列表）

数据源资源：按筛选条件查询当前环境（调用方账号与目标地域）中**已存在**的 PolarDB 集群列表，把查询结果作为返回属性供其他资源或输出引用；本资源不创建、不修改、不删除集群，新建集群仍用 `ALIYUN::POLARDB::DBCluster`。使用前提：目标集群必须已存在（栈外既有、由其他栈或手工创建）；没有集群满足筛选条件时查询结果为空列表，下游引用须考虑空结果。已知单个集群 ID 时，按通用规则直接以 String 参数传入各资源的 `DBClusterId`，无需声明本数据源；需要按版本、引擎、资源组等条件动态发现集群列表时才声明本类型。集群在同栈新建时，直接用 `Fn::GetAtt` 引用 `DBCluster` 资源的返回属性即可，不需要本数据源；确需用本数据源查询同栈新建的集群时，筛选属性不构成对集群资源的属性引用、不会形成隐式依赖，须用 `DependsOn` 保证集群创建完成后再执行查询。查询在部署或栈更新时执行，实际能查到哪些集群取决于云端真实库存与调用方权限，本页仅覆盖模板写法与离线校验，不代表这些已验证。

属性（均为 String、均为可选，依据官方 ROS 数据源页与 `GetResourceType` 属性摘要，来源见本页「官方来源」。`DbClusterId`、`DbType`、`DbVersion`、`Description`、`Expired`、`ResourceGroupId` 是查询筛选条件，`RefreshOptions` 是刷新行为选项而非筛选条件；按通用规则只填写用户要求的条件，不主动补齐其他筛选或默认值）：

- `DbClusterId`：按集群 ID 精确筛选。
- `DbType`：按数据库引擎筛选；本页离线摘要未列出其允许值，使用前按[模板引用规则与离线校验](knowledge://clouds/aliyun/products/polardb/template-rules.md)的核对顺序查官方 Schema 确认，不臆写取值。
- `DbVersion`：按引擎版本筛选，Schema 摘要列出的允许值为 `["8.0", "5.7", "5.6", "11", "14"]`；官方页对 MySQL 版本号列出 `5.6`、`5.7`，完整的版本—引擎对应关系参照[管理集群、节点与访问白名单](knowledge://clouds/aliyun/products/polardb/cluster-and-network.md)中 `DBCluster` 说明及官方 Schema；筛选值须与目标集群实际引擎版本一致才能命中。
- `Description`：按集群描述筛选。
- `Expired`：按集群是否过期筛选，允许值 `true`、`false`（字符串）。
- `ResourceGroupId`：按资源组 ID 筛选。
- `RefreshOptions`：栈更新时数据源的刷新策略，允许值 `Always`（栈更新时刷新查询结果）、`Never`（栈更新时不刷新）；默认值离线摘要未完整给出，需要依赖默认行为时先查官方 Schema 确认，用户未要求时不主动填写。

多个筛选条件的组合语义与精确匹配行为未在本页提供的官方摘要中确认，需要精确行为时以官方数据源页与 Schema 为准，不臆写未确认的行为。

字段拼写与大小写易错点：本数据源的筛选属性写作 `DbClusterId`、`DbType`、`DbVersion`（`Db` 中的 b 小写），而 `ALIYUN::POLARDB::DBCluster` 等资源写作 `DBClusterId`、`DBType`、`DBVersion`（`DB` 全大写）。ROS 属性名区分大小写，两套拼写不能互换：把另一类资源的拼写套到本数据源上属于“属性不存在”类的确定性失败，应回到官方字段名修正模板，而不是原样重试。输入与输出同样要分清：筛选属性 `DbClusterId` 是单个 String，返回属性 `DbClusterIds` 是集群 ID 列表，`DBClusters` 是集群详情列表，三者不可混写。

参数约束与属性约束是两层：模板参数的 `AllowedValues` 写在 `Parameters` 下对应参数的定义内，按用户指定限制调用方可传入的取值；资源属性 `DbVersion` 的允许值集合由官方 Schema 决定（本页离线摘要为 `["8.0", "5.7", "5.6", "11", "14"]`）。为筛选参数设置 `AllowedValues` 时应取该属性允许值集合的子集（例如只允许 `"5.7"`），避免把数据源不支持的版本传入 `Properties`；参数约束更严不代表产品只支持这些版本，属性侧的合法取值仍以官方 Schema 为准。

可引用返回属性（用于 `Fn::GetAtt` 或 `Outputs`，只能指向**已声明的本数据源资源**）：`DbClusterIds`（查询到的集群 ID 列表）、`DBClusters`（集群详情对象列表，明细字段结构以官方 Schema 为准）。二者都是列表：其他资源需要单个集群 ID 时，先用 `Fn::GetAtt` 取 `DbClusterIds`，再结合 ROS 元素选择函数（如 `Fn::Select`）按索引取元素传给下游资源的 `DBClusterId`，并先确认列表非空；对空列表取下标会导致部署失败，依赖查询结果的模板应先确认筛选条件能命中目标集群，查询是否命中由部署方在云端核对。不得对参数或伪参数写 `Fn::GetAtt`，也不要为该资源臆造标量返回属性。

最短片段（按引擎版本查询已有集群列表；占位符，逻辑 ID 与参数名以用户指定为准）：版本筛选参数为 String、不设 `Default`，由调用方提供；常见示例是按用户要求以 `AllowedValues` 把可传入取值限定为 `["5.7"]`（调用方输入约束，不是产品全局限制，见上文两层约束说明）；`Properties` 显式写出 `DbVersion` 并用 `Ref` 引用该已声明参数：

```json
"<版本筛选参数名>": {
  "Type": "String",
  "AllowedValues": [ "5.7" ]
}
```

```json
"<用户指定的数据源逻辑ID>": {
  "Type": "DATASOURCE::POLARDB::DBClusters",
  "Properties": {
    "DbVersion": { "Ref": "<版本筛选参数名>" }
  }
}
```

- 本例仅声明一个数据源资源、不创建集群，适用于“集群已存在，按筛选条件查询列表并把结果供后续资源或输出引用”的场景，示例的适用前提是环境中已存在可供查询的 MySQL 5.7 集群；不添加未要求的资源、属性、输出或参数元数据，所有参数由调用方提供。
- `DbVersion` 在 Schema 中是可选筛选条件，用户明确要求时仍经参数引用显式写入。把筛选参数的 `AllowedValues` 限定为 `["5.7"]` 是用户指定输入约束的常见示例，把本次查询限定为 MySQL 5.7 集群，不是该数据源的产品全局限制；其他版本筛选按官方 `AllowedValues` 与用户要求填写。
- 输出用 `{ "Fn::GetAtt": ["<数据源逻辑ID>", "DbClusterIds"] }` 获取集群 ID 列表；需要单个集群 ID 时按上文规则用元素选择函数取元素并确认非空，需要集群详情时改取 `DBClusters` 属性，以用户要求为准。查询结果反映查询时点的环境状态；查询是否命中集群、调用方是否具备查询权限由部署方在云端核对，本页仅覆盖模板写法与离线校验。
- 需要附加筛选（如 `DbType`、`ResourceGroupId`）时，在同一 `Properties` 内按上文筛选属性说明追加对应字段，仅补充用户要求或必需的属性；需要按环境条件启用查询或输出时，按用户明确指定使用 ROS 通用 `Conditions` 机制（写法与逐字保留要求同[开通 PolarDB for AI](knowledge://clouds/aliyun/products/polardb/ai-task.md)专题），仅在明确要求时添加，不默认追加。

## 官方来源

- DBClusters（数据源）：<https://help.aliyun.com/zh/ros/developer-reference/datasource-polardb-dbclusters>（中文官方页，本页字段与输出的依据）
