# 连接端点与访问地址

返回 [PolarDB 主入口](knowledge://clouds/aliyun/products/polardb/polardb.md)。本页覆盖 `ALIYUN::POLARDB::DBClusterEndpoint` 与 `ALIYUN::POLARDB::DBClusterEndpointAddress`。

## 选型

- 默认集群地址已满足需求：不新增端点。
- 需要独立流量入口（如只读入口）：`ALIYUN::POLARDB::DBClusterEndpoint`。
- 只需内网访问：声明端点即可获得内网连接地址，**不要声明 `DBClusterEndpointAddress`**。
- 显式需要公网地址，或变更已有私网地址：`ALIYUN::POLARDB::DBClusterEndpointAddress`。
- 白名单的两种管理途径见[集群创建与复用](knowledge://clouds/aliyun/products/polardb/cluster-create-or-reuse.md)。

## 自定义端点 DBClusterEndpoint

`DBClusterId` 必填、不可更新：同栈集群用 `Fn::GetAtt` 取集群的 `DBClusterId`，已有集群由参数传入（[端点资源页](https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-polardb-dbclusterendpoint)）。

- `EndpointType`：自定义端点用 `Custom`，不可更新。
- `ReadWriteMode`：可更新；只读入口用 `ReadOnly`，完整枚举与默认值以官方 Schema 为准。
- `AutoAddNewNodes`：可更新；`Enable` 表示新增节点自动加入端点。
- `Nodes`（List，可选、可更新）：处理该端点读请求的节点 ID 列表，指定时至少两个节点；不指定时集群内全部节点处理发往该端点的读请求。仅在明确要求限定节点时填写。
- `EndpointConfig`（Map，可选、可更新）：一致性级别（如 `ConsistLevel`）、连接池、事务拆分等高级配置；读写分离的一致性要求在此表达，字段见资源页。

返回属性按用途区分：`DBEndpointId` 是端点标识，供地址资源引用；`ConnectionString` 是连接串，供客户端连接或输出展示；`Addresses` 是 IP 地址。三者不可混用。`NetType` 是地址资源的属性，不要凭 API 术语加到端点资源上；类型名是 `DBClusterEndpoint`，不存在 `ALIYUN::POLARDB::DBEndpoint` 这类拼写。

## 地址资源 DBClusterEndpointAddress

`DBClusterId`、`DBEndpointId` 必填且不可更新：同栈端点用 `Fn::GetAtt` 取端点资源的 `DBEndpointId`，已有端点由参数传入端点标识（[地址资源页](https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-polardb-dbclusterendpointaddress)）。

- `NetType` 可选、不可更新，取值 `Public`、`Private`，**默认 `Public`**：声明本资源而不显式指定 `NetType` 就是申请公网地址。`Public` 创建、修改、删除公网地址；`Private` 仅修改已有私网地址，不能新建私网地址，也不是创建公网连接的写法。
- `ConnectionStringPrefix` 可选、可更新：长度 6–30 个字符，以字母开头，由小写字母、数字、短划线（-）组成，不能以短划线结尾。

返回属性：`ConnectionString`（连接地址）、`Address`（IP 地址）。公网地址本身不授予数据库访问权限，连接仍受账号授权、IP 白名单与网络策略约束。
