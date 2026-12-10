# 端点与连接地址

返回主入口：[云原生数据库 PolarDB](knowledge://clouds/aliyun/products/polardb/polardb.md)。

## 概念与归属

PolarDB 集群的连接地址分集群地址、主地址与自定义地址等端点。端点标识（`DBEndpointId`）与连接地址（`ConnectionString`）是不同概念、不同返回属性，勿混用。新建集群资源本身返回 `ClusterEndpointId`、`PrimaryConnectionString`、`ClusterConnectionString`（见[新建或复用集群](knowledge://clouds/aliyun/products/polardb/cluster-create-or-reuse.md)）；自定义端点与公网地址由下面两个资源管理。

## 自定义端点：ALIYUN::POLARDB::DBClusterEndpoint

何时采用：需要独立于默认集群地址的读写分离/只读入口时，在集群上创建自定义端点。字段完整定义见[官方资源定义](https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-polardb-dbclusterendpoint)。

- `DBClusterId` 归属集群（同栈资源或已有集群 ID 参数）；`EndpointType` 自定义端点取 `Custom`；`ReadWriteMode` 读写模式，只读场景取 `ReadOnly`；`AutoAddNewNodes` 取 `Enable` 表示自动纳入新增节点，按需启用。完整枚举、默认值与其他端点类型以官方 Schema 为准。
- 可引用返回属性（`Fn::GetAtt`）：`DBEndpointId`（端点标识）、`ConnectionString`（连接地址）；输出内网连接地址与端点 ID 时分别取这两个属性。
- 常见组合：在已有集群上建内网只读自定义端点，`DBClusterId` 用 `Ref` 指向集群 ID 参数，不创建公网地址资源、不改动现有网络。

最短局部片段（占位符，仅示意端点资源）：

```json
"<端点逻辑ID>": {
  "Type": "ALIYUN::POLARDB::DBClusterEndpoint",
  "Properties": {
    "DBClusterId": { "Ref": "<集群ID参数>" },
    "EndpointType": "Custom",
    "ReadWriteMode": "ReadOnly",
    "AutoAddNewNodes": "Enable"
  }
}
```

输出侧对应 `{"Fn::GetAtt": ["<端点逻辑ID>", "ConnectionString"]}` 与 `{"Fn::GetAtt": ["<端点逻辑ID>", "DBEndpointId"]}`。

## 公网/私网地址：ALIYUN::POLARDB::DBClusterEndpointAddress

何时采用：需要从公网访问某端点，或变更已有私网连接地址时。字段完整定义见[官方资源定义](https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-polardb-dbclusterendpointaddress)。

- 依赖 `DBClusterId` 与 `DBEndpointId` 定位到集群下的具体端点；`DBEndpointId` 可来自同栈 `DBClusterEndpoint` 的返回属性或已有端点。
- 申请或管理公网地址：`NetType` 取 `Public`；可用 `ConnectionStringPrefix` 自定义连接地址前缀；返回属性 `ConnectionString` 可被 `Fn::GetAtt` 引用。
- `NetType` 取 `Private` 用于变更已有私网地址，不能当作创建公网连接的写法。
- 仅需内网访问的场景不分配公网地址即可（场景选择，非产品全局限制）。外网地址本身不授予数据库访问权限；连接仍需账号、白名单与网络策略配合。

## 易错边界

- 自定义端点类型是 `ALIYUN::POLARDB::DBClusterEndpoint`，勿凭记忆改用相近但未经核对的类型名。
- `DBEndpointId` ≠ `ConnectionString`：前者是端点标识，后者是连接地址，输出时分别取对应属性。
- 把 `NetType=Private` 当公网申请写法、或给纯内网场景多余地创建公网地址资源，都是常见错误。
