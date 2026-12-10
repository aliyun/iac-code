# 新建或复用 PolarDB 集群

返回主入口：[云原生数据库 PolarDB](knowledge://clouds/aliyun/products/polardb/polardb.md)。

## 何时新建、何时复用

- 业务需要一套新集群：创建 `ALIYUN::POLARDB::DBCluster`，引擎、版本、规格、网络与白名单写入其 `Properties`。
- 集群已存在、模板只在其上叠加账号/数据库/端点/AI 等能力：不新建 `DBCluster`，用集群 ID 参数或数据源查询取得 ID；已有集群的引擎、版本、规格与网络归属由用户或部署方确认，不在模板中重复声明。

## 新建集群：ALIYUN::POLARDB::DBCluster

按操作决策组织要点，下列属性均直接位于资源 `Properties` 下，无额外配置对象或列表嵌套（完整字段见[官方资源定义](https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-polardb-dbcluster)）：

- **先定网络**：`DBClusterNetworkType` 取 `VPC` 时，`VPCId` 指向 VPC，`VSwitchId` 指向该 VPC 内的交换机，两者必须同属一个 VPC；未显式指定 `ZoneId` 时可用区由所选交换机隐式确定。属性名是 `VPCId`（VPC 全大写），个别资料写作 VpcId，生成前以官方 ROS Schema 为准。
- **再定引擎与版本**：`DBType` 如 `MySQL`；`DBVersion` 必须是字符串，不得写成数字；可用取值随引擎与地域变化，生成前查官方 Schema，不要把示例取值当完整枚举。
- **规格与付费**：`DBNodeClass` 为节点规格，可用区库存由部署方核对；`PayType` 取 `Postpaid`（按量付费）或 `Prepaid`（包年包月），`Prepaid` 的周期、续费等条件必填字段以官方 Schema 为准。
- **收紧白名单**：`SecurityIPList` 限定为实际应用网段，避免过宽放行。
- 仅写用户要求、必填或条件必填的属性，不主动补齐可选默认值；节点数量等可选能力按需启用，具体字段查官方 Schema。

可引用的返回属性（`Fn::GetAtt`，目标为已声明的集群资源）：`DBClusterId`（集群 ID）、`PrimaryConnectionString`（主连接地址）、`ClusterConnectionString`（集群连接地址）、`ClusterEndpointId`（集群端点 ID）。

最短局部片段（占位符示意，非完整模板）：

```json
"<集群逻辑ID>": {
  "Type": "ALIYUN::POLARDB::DBCluster",
  "Properties": {
    "DBType": "MySQL",
    "DBVersion": "<引擎版本>",
    "DBNodeClass": "<节点规格>",
    "PayType": "Postpaid",
    "DBClusterNetworkType": "VPC",
    "VPCId": { "Ref": "<VPC参数或资源逻辑ID>" },
    "VSwitchId": { "Ref": "<交换机参数或资源逻辑ID>" },
    "SecurityIPList": "<客户端网段>"
  }
}
```

## 复用方式一：集群 ID 参数

- 集群 ID 以无默认值的 `String` 参数传入，参数级 `AssociationProperty` 设为 `ALIYUN::POLARDB::DBCluster::DBClusterId`（控制台选择器），可配 `AssociationPropertyMetadata` 的 `RegionId`（如 `"${ALIYUN::Region}"`）。
- `AssociationProperty` / `AssociationPropertyMetadata` 是 `Parameters.<参数名>` 级字段，不是资源 `Properties`；通用参数规范见[参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
- `Account`、`Database`、`DBClusterEndpoint`、`AITask` 等的 `DBClusterId` 通过 `Ref` 引用该参数。
- 配套网络参数的控制台关联：VPC 用 `ALIYUN::ECS::VPC::VPCId`，交换机用 `ALIYUN::VPC::VSwitch::VSwitchId`，节点规格用 `ALIYUN::POLARDB::DBCluster::DBNodeClass`；交换机参数可在 `AssociationPropertyMetadata.VpcId` 写 `"${<VPC参数名>}"` 联动过滤。

## 复用方式二：查询已有集群（DATASOURCE::POLARDB::DBClusters）

数据源按过滤条件查询当前环境的集群，只读、不创建或修改集群；适合“模板不固定集群 ID、由部署环境决定目标”的场景（完整字段见[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-polardb-dbclusters)）。

- 过滤属性均可选字符串，可组合使用：`DbClusterId`（按 ID）、`DbType`（引擎）、`DbVersion`（版本）、`Description`（描述）、`Expired`（是否过期）、`ResourceGroupId`（资源组）。
- `DbVersion` 为字符串；`"8.0"`、`"5.7"`、`"5.6"` 等只是常见示例，完整版本范围以官方资源定义为准，不把示例当完整枚举或校验白名单，也不据此推断引擎与版本的对应关系。
- `Expired` 取字符串 `"true"` / `"false"`，不是布尔值。
- `RefreshOptions` 控制栈更新时数据源的刷新策略，取值 `Always`、`Never`（`Never` 表示不刷新），完整语义见官方定义。
- 返回属性（`Fn::GetAtt`）：`DbClusterIds`（集群 ID 列表）、`DBClusters`（集群详情列表）。结果是列表而非单个 ID：引用单个集群前须确认查询结果非空，再从中选定目标 ID 供其他资源的 `DBClusterId` 引用；结果数量由实际环境决定。
- 属性名大小写随资源不同：数据源是 `DbVersion` / `DbClusterId`，新建集群资源是 `DBVersion` / `DBClusterId`，以各自官方 Schema 为准。

## 易错边界

- 数据源查询不等于创建集群；复用场景不要再声明 `DBCluster` 资源，也不把引擎、白名单等既有配置再写一遍。
- `DBVersion` 写成数字、`VPCId` 误写为 `VpcId`、交换机与 VPC 不同属，都会导致模板或部署失败。
- 可用区库存、引擎支持、交换机归属与网络连通性由部署方核对，本页不宣称已验证。
