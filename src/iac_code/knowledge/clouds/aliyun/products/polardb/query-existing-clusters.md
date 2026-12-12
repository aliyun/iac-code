# 查询已有集群（DATASOURCE::POLARDB::DBClusters）

返回 [PolarDB 主入口](knowledge://clouds/aliyun/products/polardb/polardb.md)。

## 何时采用

只读数据源：按筛选条件查询调用方账号与目标地域中**已存在**的 PolarDB 集群，把结果供其他资源或输出引用；不创建、不修改、不删除集群。新建集群仍用 `ALIYUN::POLARDB::DBCluster`。

- 需要按版本、引擎、资源组等条件动态发现集群列表：声明本类型。
- 已知单个集群 ID：直接以 String 参数传入各资源的 `DBClusterId`，无需数据源。
- 同栈新建集群：直接 `Fn::GetAtt` 引用 `DBCluster` 的返回属性；确需查询同栈新建的集群时，筛选属性不构成对集群资源的属性引用、不会形成隐式依赖，须用 `DependsOn` 保证集群创建完成后再执行查询。
- 查询**可售卖节点规格**而非已有集群：用 `DATASOURCE::POLARDB::DBNodeClasses`，见[查询可售卖节点规格](knowledge://clouds/aliyun/products/polardb/query-sellable-node-classes.md)；本数据源只查已存在的集群，查规格不等于查集群。
- 查询**参数模板**（调参前核对引擎版本与是否需重启）：已知模板 ID 用 `DATASOURCE::POLARDB::ParameterGroup`，见[查询参数模板详情](knowledge://clouds/aliyun/products/polardb/query-parameter-group.md)；复用集群但模板 ID 未知时，先用 `DATASOURCE::POLARDB::ParameterGroups` 在目标地域只读列出候选、选出 ID 再查详情，见[查询参数模板列表](knowledge://clouds/aliyun/products/polardb/query-parameter-groups.md)。本页返回的 `DbType`/`DbVersion` 可作为模板筛选与匹配核对的依据（筛选属性官方描述互换的核对提示见列表专题）；本数据源只查集群，不查模板。

## 筛选属性与刷新策略

筛选属性均为 String、均为可选，只填写需要的条件（[数据源资源页](https://help.aliyun.com/zh/ros/developer-reference/datasource-polardb-dbclusters)）：

- `DbClusterId`：按集群 ID 精确筛选。
- `DbType`：按数据库引擎筛选；官方页未枚举允许值，按目标集群引擎填写，需要精确约束时查官方定义。
- `DbVersion`：按引擎版本筛选，官方 Schema 摘要列出的允许值为 `["8.0", "5.7", "5.6", "11", "14"]`；筛选值须与目标集群实际版本一致才能命中。筛选引擎另用 `DbType`。新建集群的 `DBVersion` 取值是另一层约束，见[集群创建与复用](knowledge://clouds/aliyun/products/polardb/cluster-create-or-reuse.md)。
- `Description`：按集群描述筛选。
- `Expired`：按是否过期筛选，取值 `true`、`false`（字符串）。
- `ResourceGroupId`：按资源组 ID 筛选。
- `RefreshOptions` 是栈更新时查询结果的刷新策略，不是筛选条件：官方 Schema 摘要列出允许值 `Always`（栈更新时刷新）、`Never`（栈更新时不刷新），当前文档页未列出该属性；使用前经 `GetResourceType` 或官方 Schema 确认支持情况与默认值，不臆断。首次查询在部署时执行。

多个筛选条件的组合语义官方页未说明，需要精确行为时以官方定义为准，不臆写未确认的行为。

## 拼写易错点

筛选属性写作 `DbClusterId`、`DbType`、`DbVersion`（`Db` 的 b 小写）；`ALIYUN::POLARDB::DBCluster` 等资源写作 `DBClusterId`、`DBType`、`DBVersion`（`DB` 全大写）。ROS 属性名区分大小写，两套拼写不能互换；混用属于“属性不存在”类确定性错误，应修正字段名而不是原样重试。输入与输出也要分清：`DbClusterId` 是单值筛选条件，`DbClusterIds` 是集群 ID 列表，`DBClusters` 是集群详情列表。

## 输出与空结果

返回属性 `DbClusterIds`（集群 ID 列表）、`DBClusters`（集群详情列表），都是列表，用 `Fn::GetAtt` 指向已声明的数据源资源。下游需要单个集群 ID 时，先取 `DbClusterIds` 再用 `Fn::Select` 等元素选择函数按下标取元素，**先确认列表非空**：对空列表取下标会导致部署失败。没有集群满足筛选条件时结果为空列表；查询是否命中取决于云端真实库存与调用方权限，由部署方在云端核对。最短片段（逻辑 ID 以用户指定为准）：

```json
{ "Fn::GetAtt": ["<数据源逻辑ID>", "DbClusterIds"] }
```

复用前建议经 `DBClusters` 详情核对集群状态（`Status`）、锁定状态（`LockMode`）、引擎与版本（`Engine`、`DbType`、`DbVersion`）等字段，避免选到锁定或引擎不符的集群；明细字段结构以官方数据源页为准，不要臆造标量返回属性。

## 参数约束与属性约束是两层

模板参数的 `AllowedValues` 写在 `Parameters` 下对应参数的定义内，按用户要求限制调用方可传入的取值；属性 `DbVersion` 的允许值由官方定义决定。为筛选参数设置 `AllowedValues` 时应取属性允许值集合的子集，避免把数据源不支持的版本传入 `Properties`；参数约束更严不代表产品只支持这些版本。
