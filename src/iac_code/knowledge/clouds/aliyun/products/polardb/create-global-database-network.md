# 新建与复用全球数据库网络（GDN）

返回 [PolarDB 主入口](knowledge://clouds/aliyun/products/polardb/polardb.md)。本页适用于已有主集群、需要以其为锚点新建全球数据库网络（GDN），或需先判断是否可复用既有 GDN 的场景。`ALIYUN::POLARDB::GlobalDatabaseNetwork` 用于以主集群为锚点新建 GDN，不会创建该主集群，也不是查询或导入既有 GDN 的入口。属性完整定义与官方示例见[官方 ROS 资源页](https://help.aliyun.com/zh/ros/developer-reference/aliyun-polardb-globaldatabasenetwork)。

## 先判定新建还是复用

创建前先查当前账号是否已有满足业务目标的 GDN，避免重复创建：

1. **已知 `GdnId`**：用 `DATASOURCE::POLARDB::GlobalDatabaseNetwork` 核对引擎、版本、成员集群与连接信息，见[查询 GDN 详情](knowledge://clouds/aliyun/products/polardb/query-global-database-network.md)。符合需求时复用该 ID，不声明创建资源。
2. **ID 未知或只知成员集群 ID**：用 `DATASOURCE::POLARDB::GlobalDatabaseNetworks`，按 `DbClusterId` 等已支持条件筛选，核对 `GdnIds` 与详情列表后选定目标，见[查询 GDN 列表](knowledge://clouds/aliyun/products/polardb/query-global-database-networks.md)。
3. **确认需要新建**：仅在主集群符合下述前提时声明 `ALIYUN::POLARDB::GlobalDatabaseNetwork`。两个数据源均只读，不会创建、修改或删除 GDN；创建资源也不能用来“导入”既有 GDN。
4. **按环境分支**：用 `Conditions` 分开新建与复用时，创建资源、查询资源及各自输出使用一致条件；不要对条件关闭、实际未声明的资源执行 `Fn::GetAtt`。

列表无结果时，先核对账号、筛选值、集群 ID 与云端实际归属，再决定新建；不要把一次空查询直接当作“不存在”，也不能对空列表取下标。若目标主集群已属于一个不满足需求的 GDN，不要把同一集群直接再声明为新 GDN 的主集群，应另行规划集群与网络变更。

## 主集群依赖与变更预期

`DbClusterId` 是主集群 ID，**必填且不可更新**。主集群来源决定引用方式：

- **复用既有集群**：不另声明 `ALIYUN::POLARDB::DBCluster`，由调用方用 String 参数传入 ID。参数 `Ref` 不形成对同栈集群的创建依赖，调用方须保证集群已就绪且合格。

```json
"DbClusterId": { "Ref": "<主集群ID参数>" }
```

- **同栈新建集群**：用 `ALIYUN::POLARDB::DBCluster` 的 `DBClusterId` 返回属性，形成隐式创建顺序；集群规划见[集群创建与复用](knowledge://clouds/aliyun/products/polardb/cluster-create-or-reuse.md)。隐式依赖只解决排序，不替代集群资格检查。

```json
"DbClusterId": { "Fn::GetAtt": ["<DBCluster资源逻辑ID>", "DBClusterId"] }
```

注意创建资源输入写作 `DbClusterId`，而 `DBCluster` 的返回属性写作 `DBClusterId`。不可更新意味着不能只修改原栈中的 `DbClusterId` 就期待原地更换主集群；需要换锚点时，应另行规划新 GDN、成员关系与业务切换，而不是重复提交同一更新。

官方示例采用的常见前提是：**主集群未加入 GDN，为 PolarDB MySQL 8.0.2 企业版集群版，且至少有一个只读节点**。这只是已核实的常见示例条件，不是完整支持矩阵；目标地域的 GDN 支持、引擎与版本、集群系列、节点要求和调用权限均由部署方按[产品指南](https://help.aliyun.com/zh/polardb/)及云端实际能力核对，不要从模板可解析推断服务一定接受。

## 可选配置与备注自检

`ResourceGroupId` 与 `GdnDescription` 均可选、可更新；无资源组或描述需求时不补默认值。资源组归属与权限由部署方核对；更新这两个属性不等于更换主集群，也不改变 `DbClusterId` 不可更新的约束。

提供 `GdnDescription` 时，按[官方资源页](https://help.aliyun.com/zh/ros/developer-reference/aliyun-polardb-globaldatabasenetwork)逐项自检：

1. 不能以 `http://` 或 `https://` 开头。
2. 首字符必须是大小写英文字母或中文；数字、下划线和连字符虽可出现在后续位置，但不能作首字符。
3. 内容可含大小写英文字母、中文、数字、下划线（`_`）和连字符（`-`）；不要加入此范围外的空格或标点。
4. 长度为 **2~126 个字符**。省略该可选属性与传入空字符串不同，不要为了补全字段而传空值。

例如 `GDN-生产_01` 符合这些规则；`1GDN` 首字符非法，`G` 长度不足，`https://gdn` 同时违反协议前缀与字符规则。描述校验失败属于确定性配置错误，应修正后再部署，而不是原样重试。

## 创建后输出与条件检查

创建资源可通过 `Fn::GetAtt` 返回 `GdnId`（GDN ID）、`DbType`（引擎类型）、`DbVersion`（引擎版本）、`DbClusters`（成员集群）、`Connections`（连接信息），另可返回 `CreateTime` 与 `GdnDescription`。按下游需要放入 `Outputs.Value` 或供其他资源引用，例如 GDN ID 的输出值片段：

```json
{ "Fn::GetAtt": ["<GDN资源逻辑ID>", "GdnId"] }
```

只引用已声明资源的合法顶层返回属性；`DbClusters`、`Connections` 的下级结构须查官方定义，不臆造字段路径。这些都是返回属性，不要为了指定引擎、版本或成员而写入 `Properties`。属性名区分大小写：本资源返回为 `DbType`、`DbVersion`，不要混用集群资源的 `DBType`、`DBVersion`。输出连接信息也不代表实际网络已连通，仍须核对端点、白名单、网络与权限。

若创建资源使用 `Condition`，引用它的输出应采用同一条件，避免条件关闭时仍引用未声明的资源。

## 常见故障与配置排查

按“资源声明与条件 → 属性、参数及引用 → 主集群云端资格 → 返回属性与输出”的顺序定位。字段缺失或拼写错误、备注校验失败、空列表下标、修改不可更新属性等确定性错误，先修正再部署，不原样重试；临时性资料查询失败不代表资源或属性不存在，应回到已核实的官方定义判断。

- **误建集群或重复建 GDN**：创建资源不替代 `DBCluster`；先用列表/详情数据源确认存量，已有合适 GDN 时复用其 ID。查询失败或空结果本身不会创建、修复或变更 GDN。
- **缺少主集群 ID、参数未传值或属性不存在**：确认资源类型为 `ALIYUN::POLARDB::GlobalDatabaseNetwork`，并在 `Properties` 中填写大小写准确的 `DbClusterId`，不要漏掉 `Properties` 或套用其他资源的属性拼写。设计要求调用方必填的参数，应在顶层 `Parameters` 的对应参数显式声明 `Required: true`，不要写入资源 `Properties`，也不能以省略 `Default` 替代该明示要求；`Required` 用于前端必填提示；参数未传且没有 `Default` 时仍会部署报错。主集群 ID 由 String 参数提供时，`DbClusterId` 用 `Ref` 引用该参数，并检查部署时是否实际传值。参数必填提示与资源属性必填是两层检查，缺值先补齐，不靠重试解决（[ROS 模板参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。
- **提示主集群不合格或已加入 GDN**：先核对归属，再按上述常见示例条件检查引擎版本、集群系列和只读节点；地域与实际支持仍须在云端确认，不要盲目重试或重复创建。
- **更换主集群后更新失败或不符合预期**：停止原地修改不可更新的 `DbClusterId`，重新规划创建与切换。
- **备注创建或更新失败**：依次检查 URL 前缀、首字符、允许字符和 2~126 字符长度；`GdnDescription` 可更新不代表能绕过校验。
- **条件分支引用失败**：核对资源与输出条件是否一致；复用分支不要引用仅在新分支声明的 GDN 资源。
- **输出读取失败**：核对 `Fn::GetAtt` 的资源逻辑 ID、返回属性的准确拼写及资源是否已声明；复合值先查官方结构再取下级字段。
