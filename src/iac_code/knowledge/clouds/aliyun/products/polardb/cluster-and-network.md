# 管理集群、节点与访问白名单

何时采用：新建 PolarDB 集群、为既有集群显式增删节点、独立管理访问 IP 白名单时阅读本页。复用已有集群时不声明集群资源，集群 ID 以 String 参数传入各资源；依赖写法与字段核对顺序见[模板引用规则与离线校验](knowledge://clouds/aliyun/products/polardb/template-rules.md)。


## ALIYUN::POLARDB::DBCluster（集群）

新建 PolarDB 集群，是 `Database`、`Account`、`DBClusterEndpoint` 等资源的依赖根。官方 ROS Schema 中 `DBType`、`DBVersion`、`DBNodeClass`、`PayType` 为必填且创建后不可更新（Editable=No）；`VpcId`、`VSwitchId` 在 Schema 中标记为可选（Required=No）、同样不可更新，集群网络类型 `ClusterNetworkType`（String，Schema 标记可选、不可更新）取值为 `VPC`。新建集群时仍应按业务网络要求显式指定 `VpcId`/`VSwitchId`，“Schema 可选”不等于可以省略网络规划；复用已有网络时引用同一 VPC 中的输入。

- `DBType`：数据库引擎，允许值 `MySQL`、`PostgreSQL`、`Oracle`（常用 `MySQL`）；`DBVersion`：引擎版本，必须与 `DBType` 匹配。官方页列出的对应关系如 `MySQL`→`5.6`/`8.0`、`PostgreSQL`→`11`、`Oracle`→`11`；完整允许值与地域可用性以官方 Schema 和产品文档为准，本页不固定取值组合；部署前由部署方核对目标地域的引擎支持与可用区库存。
- `DBNodeClass`：节点规格，通常引用规格参数而非写死取值；可用规格按地域/可用区以官方售卖文档为准。
- `PayType`：付费方式，允许值 `Postpaid`（按量付费）、`Prepaid`（订阅/包年包月）；默认行为以官方 Schema 为准。
- `VpcId`、`VSwitchId`（String，Schema 标记可选，不可更新）：集群所在 VPC 与交换机；复用已有 VPC 与交换机时引用同一网络中的输入，交换机必须归属所选 VPC。未经用户要求不修改既有网络。
- `SecurityIPList`（String，可选，不可更新）：集群 IP 白名单，应限制为实际需要访问的客户端网段，不要放开为任意来源。该属性创建后不可更新；如需在创建后调整白名单，改用 `ALIYUN::POLARDB::DBClusterAccessWhiteList`（其 `SecurityIps` 可更新）管理，并保持同一集群的白名单来源一致。
- `DBClusterDescription`（String，可选，可更新）：集群描述，长度 2–256 个字符，可包含字母、数字、逗号（`,`）与连字符（`-`），须以字母开头，不能以 `http://` 或 `https://` 开头；仅在用户要求时填写。

可引用的返回属性（用于 `Fn::GetAtt` 或 `Outputs`）：`DBClusterId`（集群 ID）、`PrimaryConnectionString`（主连接地址）、`ClusterConnectionString`（集群连接地址）、`ClusterEndpointId`（集群端点标识）、`PrimaryEndpointId`（主端点标识）、`DBNodeIds`（集群节点 ID 列表）、`OrderId`（订单 ID）。主地址与集群地址是不同连接串，按用途区分后选择输出，不要混用；集群的订单属性是单数 `OrderId`，不要与 `DBNodes` 返回的 `OrderIds`（订单 ID 列表）混写。完整返回属性列表见官方文档。最短引用示例（占位符，逻辑 ID 以用户指定为准）：

```json
{ "Fn::GetAtt": ["<集群资源逻辑ID>", "DBClusterId"] }
```

## ALIYUN::POLARDB::DBClusterAccessWhiteList 与 DBNodes

- `ALIYUN::POLARDB::DBClusterAccessWhiteList`：以独立资源管理集群访问 IP 白名单，依赖 `DBCluster`。属性：`DBClusterId`（String，必填）；`SecurityIps`（String，必填，可更新）为白名单列表，英文逗号分隔，支持单个 IP 与 CIDR 网段（前缀位数 1–32），每个白名单分组最多 1000 个条目；`DBClusterIPArrayName`（String，可选）为白名单分组名，产品默认值 `Default`，每个集群最多 50 个分组。可引用返回属性 `DBClusterId`。分组名属可选属性，按通用规则不主动补齐默认值，仅在用户要求指定分组时填写。白名单应限制为实际应用网段。它与 `DBCluster.SecurityIPList` 是集群属性内置白名单与独立白名单资源两种管理途径：`DBCluster.SecurityIPList` 创建后不可更新，本资源的 `SecurityIps` 可更新，创建后的白名单调整应使用本资源。同一集群的白名单来源应保持一致，避免两处同时管理造成重复或覆盖；两处同时管理时先查官方 Schema 核对分组与覆盖行为。
- `ALIYUN::POLARDB::DBNodes`：为指定集群新增节点，依赖 `DBCluster`。必填属性：`DBClusterId`（String）、`Amount`（Integer，新增节点个数，可更新）。可选属性：`ImciSwitch`（是否开启列存索引 IMCI）、`DBNodeType`（节点类型）、`ResourceGroupId`（资源组）；`ImciSwitch` 与 `DBNodeType` 的允许值官方页未完整列出，使用前查询官方 Schema 确认，不臆写取值。可引用返回属性：`DBNodeIds`（新增节点 ID 列表）、`OrderIds`（新增节点的订单 ID 列表）。新建集群的节点规格已由 `DBCluster.DBNodeClass` 描述；仅在用户明确要求显式管理节点时才声明该资源，不默认追加。新增节点是否自动加入自定义端点由端点的 `AutoAddNewNodes` 控制。

## 官方来源

- DBCluster：<https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-polardb-dbcluster>
- DBClusterAccessWhiteList：<https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-polardb-dbclusteraccesswhitelist>
- DBNodes：<https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-polardb-dbnodes>
