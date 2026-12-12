# 集群创建与复用

返回 [PolarDB 主入口](knowledge://clouds/aliyun/products/polardb/polardb.md)。本页覆盖 `ALIYUN::POLARDB::DBCluster` 的创建约束、`ALIYUN::POLARDB::DBNodes` 节点扩容与 `ALIYUN::POLARDB::DBClusterAccessWhiteList` 白名单管理；按条件查询既有集群见[查询已有集群](knowledge://clouds/aliyun/products/polardb/query-existing-clusters.md)。

## 何时新建、何时复用

- 新建：需要独立环境或目标网络中没有可复用集群时声明 `DBCluster`，同栈其他资源用 `Fn::GetAtt` 引用其返回属性，形成隐式依赖。
- 复用：集群已存在、只需编排周边资源时不声明 `DBCluster`，集群 ID 由 String 参数传入各资源的 `DBClusterId`；不要对参数写 `Fn::GetAtt`，未经用户要求不修改既有网络与白名单。

## 集群必填项与引擎版本

官方 ROS Schema 中 `DBType`、`DBVersion`、`DBNodeClass`、`PayType` 必填；前三项不可更新，引擎或版本选错只能重建集群，`PayType` 可更新（[DBCluster 资源页](https://help.aliyun.com/zh/ros/developer-reference/aliyun-polardb-dbcluster)）。

- `DBType`：`MySQL`、`PostgreSQL`、`Oracle`。
- `DBVersion` 须与引擎匹配。官方资源页列出的常见组合如 MySQL→`5.6`/`8.0`、PostgreSQL→`11`/`16`、Oracle→`11`（常见示例，完整允许值随官方页更新，不据此固定取值组合）；目标地域的引擎支持与可用区库存由部署方在云端核对。查询既有集群时数据源 `DbVersion` 的筛选允许值是另一层约束，见[查询已有集群](knowledge://clouds/aliyun/products/polardb/query-existing-clusters.md)。
- `DBNodeClass`：节点规格，通常引用规格参数而非写死取值；可售规格按地域/可用区见资源页链接的各引擎规格表。新建前可按可用区、引擎版本与付费类型动态查询当前可售规格并回填本属性，见[查询可售卖节点规格](knowledge://clouds/aliyun/products/polardb/query-sellable-node-classes.md)。Serverless 集群需使用专门节点规格（官方 PostgreSQL Serverless 示例使用 `polar.pg.sl.small`），完整取值见资源页。
- `PayType`：`Postpaid`（按量付费）、`Prepaid`（包年包月）。

## 网络规划

`ClusterNetworkType` 当前仅支持 `VPC`。`VpcId`、`VSwitchId` 在 Schema 中标记可选且不可更新，但“Schema 可选”不等于可以省略网络规划：新建时按业务网络要求显式指定，交换机必须归属所选 VPC；复用已有网络时引用同一 VPC 中的输入。用户要求参数关联元数据时，常用 `AssociationProperty` 标识：VPC ID 用 `ALIYUN::ECS::VPC::VPCId`，交换机 ID 用 `ALIYUN::VPC::VSwitch::VSwitchId`，节点规格用 `ALIYUN::POLARDB::DBCluster::DBNodeClass`，选择已有集群用 `ALIYUN::POLARDB::DBCluster::DBClusterId`。

## 白名单：两种管理途径选一

- 建集群时一次性设置：`DBCluster.SecurityIPList`（可选，多个 IP 用英文逗号分隔），**创建后不可更新**。
- 创建后调整或独立管理分组：`ALIYUN::POLARDB::DBClusterAccessWhiteList`，依赖集群。`SecurityIps` 必填、可更新，英文逗号分隔，支持单个 IP 与 CIDR 网段（前缀位数 1–32），每组最多 1000 个条目；`DBClusterIPArrayName` 可选、不可更新，为分组名，默认 `Default`，每个集群最多 50 个分组；返回属性 `DBClusterId`（[白名单资源页](https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-polardb-dbclusteraccesswhitelist)）。

同一白名单分组只在一处表达，避免相互覆盖；白名单限制为实际需要访问的客户端网段，不要放开为任意来源。

## 集群描述

`DBClusterDescription` 可选、可更新：长度 2–256 个字符，以英文字母或汉字开头，可包含英文字母、汉字、数字、半角逗号与短划线（-），不能以 `http://` 或 `https://` 开头。

## 返回属性与输出选择

`DBCluster` 常用返回属性：标识类 `DBClusterId`、`PrimaryEndpointId`、`ClusterEndpointId` 供下游资源引用；连接串类 `PrimaryConnectionString`（主地址）与 `ClusterConnectionString`（集群地址）对应不同访问路径，按用途区分后输出，不要混用。另有 `DBNodeIds`（节点 ID 列表）与 `OrderId`（订单 ID，单数，不要与 `DBNodes` 的 `OrderIds` 列表混写）。完整列表见资源页。最短引用片段（占位符，逻辑 ID 以用户指定为准）：

```json
{ "Fn::GetAtt": ["<集群资源逻辑ID>", "DBClusterId"] }
```

## 新增节点：DBNodes

仅在用户明确要求新增或管理节点时声明 `ALIYUN::POLARDB::DBNodes`；新建集群的初始节点规格已由 `DBCluster.DBNodeClass` 描述，不默认追加。必填：`DBClusterId`（String，不可更新）、`Amount`（Integer，可更新）——`Amount` 是要新增的节点数量，扩容通过更新 `Amount` 表达。常用可选属性（[DBNodes 资源页](https://help.aliyun.com/zh/ros/developer-reference/aliyun-polardb-dbnodes)）：

- `DBNodeType`：节点类型，常见取值 `RO`、`STANDBY`、`DLNode`，完整定义见资源页。
- `ImciSwitch`：是否开启列存索引 IMCI，常见取值 `ON`、`OFF`。
- `EndpointBindList`：新增节点要加入的端点 ID 列表；省略时新增节点加入 `AutoAddNewNodes` 为 `Enable` 的端点（见[连接端点与访问地址](knowledge://clouds/aliyun/products/polardb/endpoints-and-access.md)）。扩容后读流量不达预期时，先查端点的自动纳入设置与该属性。
- `ResourceGroupId`：资源组。

返回属性：`DBNodeIds`（新增节点 ID 列表）、`OrderIds`（订单 ID 列表）。
