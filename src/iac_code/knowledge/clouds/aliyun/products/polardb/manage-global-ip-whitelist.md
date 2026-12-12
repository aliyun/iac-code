# 统一管理多集群 IP 白名单

返回 [PolarDB 主入口](knowledge://clouds/aliyun/products/polardb/polardb.md)。本页覆盖 `ALIYUN::POLARDB::GlobalSecurityIPGroup` 的选型、命名、容量与更新检查点；该资源不依赖同栈集群，可独立创建。建集群时的 `SecurityIPList` 与集群级 `DBClusterAccessWhiteList` 仍见[集群创建与复用](knowledge://clouds/aliyun/products/polardb/cluster-create-or-reuse.md)。

## 三条白名单途径怎么选

| 途径 | 何时采用 | 更新与影响 |
| --- | --- | --- |
| `DBCluster.SecurityIPList` | 新建集群时一次性写入初始访问来源 | 创建后不可更新；后续调整走集群级白名单 |
| `ALIYUN::POLARDB::DBClusterAccessWhiteList` | 单个集群创建后独立调整名单或分组 | `SecurityIps` 可更新，影响仅该集群 |
| `ALIYUN::POLARDB::GlobalSecurityIPGroup` | 多个集群复用同一套访问来源，希望集中维护 | `GIpList` 可更新；修改会影响所有已关联集群 |

同一套来源 IP 只选一种维护途径；不要在全局模板与集群级名单之间逐条复制，否则仍会漂移。

选择全局模板前先确认目标集群是否都在模板可关联的地域内。官方 PolarDB MySQL 产品指南说明：单个集群可关联多个模板，一个模板可关联多个集群，但集群仅支持关联同一地域下的模板；跨地域集群不能把一个全局模板当作统一方案，其他引擎的支持以对应产品文档与 ROS Schema 为准（[设置全局 IP 白名单模板](https://help.aliyun.com/zh/polardb/polardb-for-mysql/user-guide/configure-a-global-ip-whitelist-template)）。

## 创建模板不等于绑定生效

`GlobalSecurityIPGroup` 的 ROS 属性表只有 `GlobalIgName`、`GIpList`、`ResourceGroupId`，没有绑定集群的输入。因此创建成功只表示得到一个模板，**不表示任何 PolarDB 集群已经可被这套来源访问**。需要把模板应用到集群时，按官方产品文档的关联流程或对应接口核对操作，不要在 ROS 模板里臆造 `DBClusterId`、`ClusterIds` 之类的绑定属性；本资源可输出的也只有模板 ID（[ROS 资源页](https://help.aliyun.com/zh/ros/developer-reference/aliyun-polardb-globalsecurityipgroup)）。

## 命名、容量与更新检查点

- `GlobalIgName`：必填、不可更新。名称由小写字母、数字、下划线组成，以字母开头，以字母或数字结尾，长度 2–120 字符。常见合法示例：`app_reader`、`ops2`、`a0`。常见失败示例：`AppReader`（大写）、`app-reader`（短划线）、`应用白名单`（中文）、`1app`（数字开头）、`app_`（下划线结尾）、`a`（长度不足）。示例只用于排错，完整定义以官方资源页为准。
- `GIpList`：必填、可更新，值为 IP 地址或地址段列表，至少 1 项。ROS 资源页写明“所有 IP 白名单累计支持添加 1000 个 IP 地址或地址段”（[ROS 资源页](https://help.aliyun.com/zh/ros/developer-reference/aliyun-polardb-globalsecurityipgroup)）；产品指南还提示单个模板最多 1000 个 IP 地址（[设置全局 IP 白名单模板](https://help.aliyun.com/zh/polardb/polardb-for-mysql/user-guide/configure-a-global-ip-whitelist-template)）。创建前合并重复来源、核对地址段与单个 IP 的包含关系，并按官方口径确认剩余容量，不要把 1000 理解为每个模板可重复使用的独立额度。
- 模板与关联关系：产品指南说明单个集群可关联多个模板、一个模板可关联多个集群，但未给出模板数量或关联数量上限（[设置全局 IP 白名单模板](https://help.aliyun.com/zh/polardb/polardb-for-mysql/user-guide/configure-a-global-ip-whitelist-template)）；需要大规模使用时先在控制台或 OpenAPI 核对实际配额，不要重复新建同名或同用途模板。
- `ResourceGroupId`：可选、可更新，用于资源组归属；是否填写以账号的资源管理要求为准。
- `Fn::GetAtt` 仅可取 `GlobalSecurityGroupId`（模板 ID），例如 `{ "Fn::GetAtt": ["<模板逻辑ID>", "GlobalSecurityGroupId"] }`。不要把模板 ID 当作集群 ID、端点 ID 或绑定关系输出。

## 变更行为与排错

- **改 IP**：更新 `GIpList` 并执行栈更新。官方产品指南说明修改会在所有已关联集群生效，先确认变更窗口、灰度或回滚方案，不要因为它是“模板”就忽略影响面。
- **改名**：`GlobalIgName` 不可更新。不要按原地改名排期；如确实要换名，先核对 ROS 对该资源的替换影响、新旧模板 ID 与既有关联关系，避免下游继续引用旧 ID 或误以为关联自动迁移。
- **改资源组**：`ResourceGroupId` 可更新，按资源组管理流程核对权限与归属。
- **删除模板**：产品指南说明删除全局 IP 白名单模板会同步删除已关联集群的 IP 白名单配置（[设置全局 IP 白名单模板](https://help.aliyun.com/zh/polardb/polardb-for-mysql/user-guide/configure-a-global-ip-whitelist-template)）；删除前先确认关联关系和恢复方案。
- **创建后访问不通**：除核对 IP 与网络外，先确认模板是否已关联到目标集群；只创建 `GlobalSecurityIPGroup` 不能推出集群访问已生效。
