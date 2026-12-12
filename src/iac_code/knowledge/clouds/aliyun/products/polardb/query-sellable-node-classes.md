# 查询可售卖节点规格（DATASOURCE::POLARDB::DBNodeClasses）

返回 [PolarDB 主入口](knowledge://clouds/aliyun/products/polardb/polardb.md)。本页覆盖新建集群前按条件查询当前可售卖节点规格、把查询输出接回集群规格输入；查询**已存在集群**是另一件事，见[查询已有集群](knowledge://clouds/aliyun/products/polardb/query-existing-clusters.md)。

## 何时采用

只读数据源：查询 PolarDB 当前**可售卖**的节点规格，不创建、不修改任何资源（[数据源资源页](https://help.aliyun.com/zh/ros/developer-reference/datasource-polardb-dbnodeclasses)）。典型场景：新建集群前按可用区、引擎版本与付费类型查询当前可售规格，用查询输出驱动 `ALIYUN::POLARDB::DBCluster` 的 `DBNodeClass` 选择，而不是在模板里写死规格取值。

- 需要按条件动态确定可售规格：声明本类型，把输出接回集群规格输入。
- 规格已确定：直接经参数传给 `DBCluster.DBNodeClass`，无需数据源；建集群的规格约束与静态规格表见[集群创建与复用](knowledge://clouds/aliyun/products/polardb/cluster-create-or-reuse.md)。
- 边界：本类型查的是**规格**（当前能买什么），不是集群（账号里已有什么）。两类数据源的筛选属性与返回结构都不同，不能互相替代；按条件发现既有集群用 `DATASOURCE::POLARDB::DBClusters`，见[查询已有集群](knowledge://clouds/aliyun/products/polardb/query-existing-clusters.md)。
- 调参前核对**参数模板**：用 `DATASOURCE::POLARDB::ParameterGroup` 按模板 ID 查单个模板详情，见[查询参数模板详情](knowledge://clouds/aliyun/products/polardb/query-parameter-group.md)；查规格与查模板是两件事。

## 条件必填与筛选属性

属性均为 String（[数据源资源页](https://help.aliyun.com/zh/ros/developer-reference/datasource-polardb-dbnodeclasses)）：

- `PayType` **必填**，是唯一无条件必填项：`Postpaid`（按量付费/后付费）、`Prepaid`（包年包月/预付费）。即使其他条件全部省略也必须显式提供；可售结果随付费类型不同，先定付费方式再查。
- `DBType` 可选：`MySQL`、`PostgreSQL`、`Oracle`。**指定 `DBType` 时必须同时指定 `DBVersion`**，漏写属于确定性错误，应补齐属性而不是原样重试。
- `DBVersion` 条件必填（随 `DBType`）。官方数据源页列出的版本筛选取值：MySQL `5.6`/`5.7`/`8.0`，PostgreSQL `11`，Oracle `11`。这是数据源筛选层的约束，与 `DBCluster` 创建页的 `DBVersion` 枚举是**两层约束，不可混用**（创建页另列 PostgreSQL `16` 等组合，见[集群创建与复用](knowledge://clouds/aliyun/products/polardb/cluster-create-or-reuse.md)）：能创建的版本不一定能在此筛选，筛选枚举也不能当作建集群版本的校验白名单。GetResourceType 元数据摘要可能截断或写法不同（如 MySQL 8 系写作 `8`），精确允许值以官方数据源页或完整 Schema 定义为准，不据截断摘录固化白名单。
- `ZoneId` 可选：按可用区过滤，官方页说明可用区 ID 可经 `DescribeRegions` 查询。指定可用区新建集群时，填写与集群规划（交换机所在可用区）一致的目标可用区，避免查到其他可用区的规格。
- `DBNodeClass` 可选：按规格过滤，可用于确认某个规格当前是否可售；取值见官方页链接的企业版计算节点规格表，不在本页编造具体规格取值。
- 拼写注意：本数据源属性写作 `DBType`/`DBVersion`/`DBNodeClass`（`DB` 全大写），与 `DATASOURCE::POLARDB::DBClusters` 的 `DbType`/`DbVersion` 拼写不同；ROS 属性名区分大小写，两套属性名不能互换，混用属于“属性不存在”类确定性错误。

例：MySQL 8.0、按量付费、指定可用区时的最小属性组合——`PayType` 必填，`DBType` 触发 `DBVersion` 条件必填，`ZoneId` 按目标可用区过滤（局部片段，占位符与逻辑 ID 以用户指定为准）：

```json
"PayType": "Postpaid", "DBType": "MySQL", "DBVersion": "8.0", "ZoneId": { "Ref": "<可用区参数>" }
```

## 刷新策略 RefreshOptions

栈**更新**时查询结果的刷新策略，不是筛选条件：`Never`（默认值，更新栈时不刷新数据源）、`Always`（每次栈更新都刷新）。默认值意味着首次部署后规格列表可能随云端售卖变化而过期；需要每次更新都取最新可售列表时显式写 `Always`，希望结果稳定可复现时保留默认。首次查询在部署时执行。

## 输出与接回集群规格输入

`Fn::GetAtt` 返回两个列表，用途不同：

- `DBNodeClassIds`：节点规格 ID 列表，适合经元素选择后直接回填 `DBCluster.DBNodeClass`。
- `DBNodeClasses`：节点规格详情列表，每项含 `Category`（集群系列：`Normal` 集群版、`basic` 单节点、`archive` 历史库）、`DBNodeClass`（节点规格）、`Engine`（数据库引擎版本）、`ZoneId`（可用区）。先经详情核对系列、引擎版本与可用区符合设计，再决定选哪个规格，避免把历史库或单节点规格误用于新建生产集群；明细结构以官方页为准，不要臆造标量返回属性。

下游需要单个规格时，先取 `DBNodeClassIds` 再用 `Fn::Select` 等元素选择函数按下标取元素，**先确认列表非空**：条件过严或云端无货时结果为空列表，对空列表取下标会导致部署失败，应放宽筛选或更换可用区，而不是原样重试。最短回填片段（逻辑 ID 以用户指定为准）：

```json
{ "Fn::Select": [0, { "Fn::GetAtt": ["<数据源逻辑ID>", "DBNodeClassIds"] }] }
```

把该表达式写入 `DBCluster.DBNodeClass`，即形成对数据源的属性引用与隐式依赖，ROS 先执行查询再创建集群，无需额外 `DependsOn`。仅需输出整个列表时用 `{ "Fn::GetAtt": ["<数据源逻辑ID>", "DBNodeClassIds"] }`；需要展示或人工核对系列与可用区时输出 `DBNodeClasses`。

数据源查询不替代集群自身的必填项：`DBCluster` 的 `DBType`、`DBVersion`、`DBNodeClass`、`PayType` 仍按集群资源页约束显式写入。

## 易错边界

- 模板参数的 `AllowedValues`（如把付费类型参数限定为 `Postpaid`）写在 `Parameters` 下对应参数定义内，是调用方输入层约束；属性允许值由官方定义决定，两层不能互相替代。
- 查询到规格不等于预留库存：实际可售库存与可用区售卖状态由部署方在云端核对。
- 查询只是选型输入：`DBCluster.DBNodeClass` 创建后不可更新，建成后调整节点仍走[集群创建与复用](knowledge://clouds/aliyun/products/polardb/cluster-create-or-reuse.md)的重建或扩容路径。
